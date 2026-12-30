package com.rawr.doom

import android.Manifest
import android.annotation.SuppressLint
import android.app.Activity
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.RectF
import android.graphics.SurfaceTexture
import android.graphics.Typeface
import android.hardware.camera2.CameraCaptureSession
import android.hardware.camera2.CameraCharacteristics
import android.hardware.camera2.CameraDevice
import android.hardware.camera2.CameraManager
import android.hardware.camera2.CaptureRequest
import android.os.Bundle
import android.os.Handler
import android.os.HandlerThread
import android.os.SystemClock
import android.util.Log
import android.util.Size
import android.view.KeyEvent
import android.view.MotionEvent
import android.view.Surface
import android.view.TextureView
import android.view.View
import android.widget.FrameLayout
import java.io.File
import kotlin.math.abs
import kotlin.math.hypot

/** The entrance: the phone's camera opens, a dinosaur walks into the viewfinder, and taking his picture starts the game. */
class IntroActivity : Activity(), TextureView.SurfaceTextureListener {
    private lateinit var texture: TextureView
    private lateinit var scene: Scene
    private lateinit var sounds: Sounds
    private var device: CameraDevice? = null
    private var worker: HandlerThread? = null
    private var visible = false

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        sounds = Sounds(this, Progress(this).sound)
        texture = TextureView(this).also { it.surfaceTextureListener = this }
        scene = Scene(this)
        setContentView(FrameLayout(this).apply { setBackgroundColor(Color.BLACK); addView(texture); addView(scene) })
        hideBars(window)
        val failed = File(filesDir, "last_error.txt")
        if (failed.exists()) { scene.note = "The game stopped: " + failed.readText().trim().take(90); failed.delete() }
        if (checkSelfPermission(Manifest.permission.CAMERA) != PackageManager.PERMISSION_GRANTED) requestPermissions(arrayOf(Manifest.permission.CAMERA), 1)
    }

    override fun onRequestPermissionsResult(code: Int, permissions: Array<String>, results: IntArray) { super.onRequestPermissionsResult(code, permissions, results); open() }
    override fun onResume() { super.onResume(); visible = true; hideBars(window); scene.restart(); open() }
    override fun onPause() { visible = false; close(); super.onPause() }
    override fun onDestroy() { sounds.release(); super.onDestroy() }

    override fun onKeyDown(code: Int, e: KeyEvent): Boolean {
        if (code == KeyEvent.KEYCODE_CAMERA || code == KeyEvent.KEYCODE_VOLUME_DOWN || code == KeyEvent.KEYCODE_VOLUME_UP) { if (e.repeatCount == 0) scene.shoot(); return true }
        return super.onKeyDown(code, e)
    }
    override fun onKeyUp(code: Int, e: KeyEvent): Boolean = code == KeyEvent.KEYCODE_CAMERA || code == KeyEvent.KEYCODE_VOLUME_DOWN || code == KeyEvent.KEYCODE_VOLUME_UP || super.onKeyUp(code, e)

    // ------------------------------------------------------------ the phone's camera, preview only
    override fun onSurfaceTextureAvailable(s: SurfaceTexture, w: Int, h: Int) = open()
    override fun onSurfaceTextureSizeChanged(s: SurfaceTexture, w: Int, h: Int) {}
    override fun onSurfaceTextureDestroyed(s: SurfaceTexture): Boolean { close(); return true }
    override fun onSurfaceTextureUpdated(s: SurfaceTexture) { scene.live = true }

    @SuppressLint("MissingPermission")
    private fun open() {
        if (!visible || device != null || !texture.isAvailable || worker != null) return
        if (checkSelfPermission(Manifest.permission.CAMERA) != PackageManager.PERMISSION_GRANTED) return
        val thread = HandlerThread("camera").also { it.start(); worker = it }
        val handler = Handler(thread.looper)
        try {
            val m = getSystemService(Context.CAMERA_SERVICE) as CameraManager
            val id = m.cameraIdList.firstOrNull { m.getCameraCharacteristics(it).get(CameraCharacteristics.LENS_FACING) == CameraCharacteristics.LENS_FACING_BACK } ?: m.cameraIdList.first()
            val sizes = m.getCameraCharacteristics(id).get(CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP)!!.getOutputSizes(SurfaceTexture::class.java)
            val size = sizes.filter { abs(it.width * 3 - it.height * 4) < 8 && it.width <= 1920 }.maxByOrNull { it.width } ?: Size(640, 480)
            texture.surfaceTexture!!.setDefaultBufferSize(size.width, size.height)
            val surface = Surface(texture.surfaceTexture)
            m.openCamera(id, object : CameraDevice.StateCallback() {
                override fun onOpened(d: CameraDevice) {
                    if (!visible) { d.close(); return }
                    device = d
                    try {
                        val request = d.createCaptureRequest(CameraDevice.TEMPLATE_PREVIEW).apply { addTarget(surface); set(CaptureRequest.CONTROL_AF_MODE, CaptureRequest.CONTROL_AF_MODE_CONTINUOUS_PICTURE) }.build()
                        @Suppress("DEPRECATION")
                        d.createCaptureSession(listOf(surface), object : CameraCaptureSession.StateCallback() {
                            override fun onConfigured(s: CameraCaptureSession) { try { s.setRepeatingRequest(request, null, handler) } catch (e: Exception) { Log.w(TAG, "preview", e) } }
                            override fun onConfigureFailed(s: CameraCaptureSession) { Log.w(TAG, "preview could not be configured") }
                        }, handler)
                    } catch (e: Exception) { Log.w(TAG, "session", e) }
                }
                override fun onDisconnected(d: CameraDevice) { d.close(); if (device === d) device = null }
                override fun onError(d: CameraDevice, error: Int) { Log.w(TAG, "camera error $error"); d.close(); if (device === d) device = null }
            }, handler)
        } catch (e: Exception) { Log.w(TAG, "camera", e) }                                  // no camera: the painted view stays
    }

    private fun close() { try { device?.close() } catch (e: Exception) { Log.w(TAG, "close", e) }; device = null; worker?.quitSafely(); worker = null; scene.live = false }
    private fun play() { startActivity(Intent(this, GameActivity::class.java)); @Suppress("DEPRECATION") overridePendingTransition(android.R.anim.fade_in, android.R.anim.fade_out) }

    // ------------------------------------------------------------ dinosaur, shutter and effects over the preview
    @SuppressLint("ViewConstructor")
    private inner class Scene(context: Context) : View(context) {
        @Volatile var live = false
        var note: String? = null
        private fun pic(id: Int) = BitmapFactory.decodeResource(resources, id, BitmapFactory.Options().apply { inScaled = false })
        private inner class Guest(a: Int, b: Int, d: Int, e: Int, t: Int, f: Int, r0: Int, r1: Int, val voice: Int) { val walk = listOf(a, b, d, e).map { pic(it) }; val turn = pic(t); val front = pic(f); val roar = listOf(pic(r0), pic(r1)) }
        // a different visitor every time
        private fun visitor(n: Int) = when (n) {
            1 -> Guest(R.drawable.trike_walk0, R.drawable.trike_walk1, R.drawable.trike_walk2, R.drawable.trike_walk3, R.drawable.trike_turn, R.drawable.trike_front, R.drawable.trike_roar0, R.drawable.trike_roar1, Sounds.TRIKE)
            2 -> Guest(R.drawable.long_walk0, R.drawable.long_walk1, R.drawable.long_walk2, R.drawable.long_walk3, R.drawable.long_turn, R.drawable.long_front, R.drawable.long_roar0, R.drawable.long_roar1, Sounds.LONG)
            3 -> Guest(R.drawable.ptero_walk0, R.drawable.ptero_walk1, R.drawable.ptero_walk2, R.drawable.ptero_walk3, R.drawable.ptero_turn, R.drawable.ptero_front, R.drawable.ptero_roar0, R.drawable.ptero_roar1, Sounds.PTERO)
            else -> Guest(R.drawable.rex_walk0, R.drawable.rex_walk1, R.drawable.rex_walk2, R.drawable.rex_walk3, R.drawable.rex_turn, R.drawable.rex_front, R.drawable.rex_roar0, R.drawable.rex_roar1, Sounds.RAWR)
        }
        private var turnNo = if (Progress(context).unlocked > 1) (System.currentTimeMillis() / 1000 % 4).toInt() else 0
        private var guest = visitor(turnNo)
        private val backdrop = pic(R.drawable.backdrop)
        private val pixels = Paint().apply { isFilterBitmap = false }
        private val smooth = Paint(Paint.FILTER_BITMAP_FLAG)
        private val p = Paint(Paint.ANTI_ALIAS_FLAG)
        private val text = Paint(Paint.ANTI_ALIAS_FLAG).apply { textAlign = Paint.Align.CENTER; typeface = Typeface.DEFAULT_BOLD }
        private val view = RectF(); private val r = RectF()
        private var start = 0L; private var shot = 0L; private var roared = false; private var locked = false; private var gone = false
        private var frozen: Bitmap? = null; private var launched = false
        private var sx = 0f; private var sy = 0f; private var sr = 0f

        fun restart() { guest = visitor(turnNo++ % 4); start = SystemClock.uptimeMillis(); shot = 0; roared = false; locked = false; gone = false; frozen = null; launched = false; invalidate() }

        override fun onLayout(changed: Boolean, l: Int, t: Int, rr: Int, b: Int) {
            val w = width.toFloat(); val h = height.toFloat(); val vh = minOf(w * 4 / 3, h * .72f); val vw = vh * 3 / 4; val top = (h * .09f).coerceAtMost((h - vh) / 2)
            view.set((w - vw) / 2, top, (w + vw) / 2, top + vh)
            texture.layoutParams = FrameLayout.LayoutParams(vw.toInt(), vh.toInt()).apply { leftMargin = view.left.toInt(); topMargin = view.top.toInt() }
            post { texture.requestLayout() }
            sx = w / 2; sr = w * .1f; sy = (view.bottom + h) / 2
        }

        private val present get() = !gone && shot == 0L && SystemClock.uptimeMillis() - start > WALK_FROM + 600

        fun shoot() {
            if (shot != 0L) return
            if (!present) { sounds.play(Sounds.SHUTTER, .5f); if (gone) restart(); return }
            shot = SystemClock.uptimeMillis(); sounds.play(Sounds.SHUTTER)
            frozen = (if (live) texture.getBitmap(330, 440) else null) ?: Bitmap.createScaledBitmap(backdrop, 330, 440, true)
            invalidate()
        }

        @SuppressLint("ClickableViewAccessibility")
        override fun onTouchEvent(e: MotionEvent): Boolean {
            if (e.actionMasked == MotionEvent.ACTION_DOWN && (hypot(e.x - sx, e.y - sy) < sr * 1.6f || view.contains(e.x, e.y) && (present || gone))) shoot()
            return true
        }

        private fun dino(c: Canvas, b: Bitmap, x: Float, white: Float = 0f) {
            val k = view.width() / 128f; val ground = view.top + view.height() * .86f
            p.color = Color.argb(90, 40, 34, 26); c.drawOval(x - 22 * k, ground - 4 * k, x + 22 * k, ground + 4 * k, p)
            r.set(x - 42 * k, ground - 74 * k, x + 42 * k, ground + 4 * k); c.drawBitmap(b, null, r, pixels)
            if (white > 0) { pixels.colorFilter = android.graphics.PorterDuffColorFilter(Color.argb((white * 255).toInt(), 255, 255, 250), android.graphics.PorterDuff.Mode.SRC_ATOP); c.drawBitmap(b, null, r, pixels); pixels.colorFilter = null }
        }
        private fun pill(c: Canvas, s: String, y: Float, size: Float) { text.textSize = size; val half = text.measureText(s) / 2 + size; p.color = Color.argb(220, 12, 12, 14); c.drawRoundRect(view.centerX() - half, y - size, view.centerX() + half, y + size, size, size, p); text.color = Color.rgb(255, 214, 150); c.drawText(s, view.centerX(), y + size * .36f, text) }

        override fun onDraw(c: Canvas) {
            val now = SystemClock.uptimeMillis(); val t = now - start; val cx = view.centerX(); val w = view.width()
            if (!live && frozen == null) c.drawBitmap(backdrop, null, view, smooth)
            c.save(); c.clipRect(view)
            if (shot == 0L) when {
                t < WALK_FROM || gone -> {}
                t < WALK_TO -> dino(c, guest.walk[((t - WALK_FROM) / 130 % 4).toInt()], cx + w * .82f * (1 - (t - WALK_FROM) / (WALK_TO - WALK_FROM).toFloat()))
                t < WALK_TO + 300 -> dino(c, guest.turn, cx)
                t < WALK_TO + 900 -> dino(c, guest.front, cx)
                t < WALK_TO + 2000 -> { if (!roared) { roared = true; sounds.play(guest.voice) }; dino(c, guest.roar[((t - WALK_TO) / 260 % 2).toInt()], cx); pill(c, "RAWR!", view.top + w * .1f, w * .055f) }
                t < LEAVES -> {
                    dino(c, guest.front, cx); val green = t > WALK_TO + 2500
                    if (green && !locked) { locked = true; sounds.play(Sounds.LOCK) }
                    p.style = Paint.Style.STROKE; p.strokeWidth = w * .008f; p.color = if (green) Color.rgb(110, 236, 120) else Color.WHITE
                    val g = view.top + view.height() * .88f; val x0 = cx - w * .24f; val x1 = cx + w * .24f; val y0 = g - w * .62f; val a = w * .07f
                    for ((x, d) in listOf(x0 to 1f, x1 to -1f)) for ((y, e) in listOf(y0 to 1f, g to -1f)) { c.drawLine(x, y, x + a * d, y, p); c.drawLine(x, y, x, y + a * e, p) }
                    p.style = Paint.Style.FILL; pill(c, "Take his picture!", view.top + w * .1f, w * .05f)
                }
                t < LEAVES + 1700 -> { val x = cx - w * .82f * (t - LEAVES) / 1700f; dino(c, guest.walk[((t - LEAVES) / 130 % 4).toInt()], x) }
                else -> gone = true
            } else {
                val s = now - shot; val f = frozen
                if (f != null) {
                    val block = when { s < 450 -> 1; s < 600 -> 6; s < 750 -> 12; s < 900 -> 22; else -> 36 }
                    if (block == 1) { c.drawBitmap(f, null, view, smooth); dino(c, guest.roar[0], cx, .55f) } else c.drawBitmap(Bitmap.createScaledBitmap(f, 330 / block, 440 / block, true), null, view, pixels)
                }
                if (s < 420) { p.color = Color.argb((225 * (1 - s / 420f)).toInt(), 255, 255, 252); c.drawRect(view, p) }
                if (s > 750) pill(c, "Turn your phone sideways", view.centerY(), w * .045f)
                if (s > 1300 && !launched) { launched = true; play() }
            }
            c.restore()
            if (gone && shot == 0L) pill(c, "Tap to call him back", view.top + w * .1f, w * .042f)
            note?.let { text.textSize = w * .03f; text.color = Color.rgb(255, 150, 120); c.drawText(it, cx, view.bottom + w * .06f, text) }
            p.style = Paint.Style.STROKE; p.strokeWidth = sr * .1f; p.color = Color.rgb(240, 238, 232); c.drawCircle(sx, sy, sr, p)
            p.style = Paint.Style.FILL; c.drawCircle(sx, sy, sr * (if (shot != 0L && now - shot < 200) .66f else .78f), p)
            if (!gone && !launched) postInvalidateOnAnimation()
        }
    }

    private companion object { const val TAG = "RawrDoom"; const val WALK_FROM = 2000L; const val WALK_TO = 3700L; const val LEAVES = 14000L }
}
