package com.rawr.doom

import android.Manifest
import android.annotation.SuppressLint
import android.app.Activity
import android.app.AlertDialog
import android.content.ActivityNotFoundException
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.BitmapFactory
import android.graphics.Color
import android.graphics.RectF
import android.graphics.SurfaceTexture
import android.hardware.camera2.CameraCaptureSession
import android.hardware.camera2.CameraCharacteristics
import android.hardware.camera2.CameraDevice
import android.hardware.camera2.CameraManager
import android.hardware.camera2.CaptureRequest
import android.net.Uri
import android.os.Bundle
import android.os.Handler
import android.os.HandlerThread
import android.util.Log
import android.util.Size
import android.view.Gravity
import android.view.KeyEvent
import android.view.Surface
import android.view.TextureView
import android.widget.FrameLayout
import android.widget.TextView
import java.io.File
import kotlin.math.abs

/** The entrance: the phone's camera opens, a dinosaur walks into the viewfinder, and taking his picture starts the game. */
class IntroActivity : Activity(), TextureView.SurfaceTextureListener {
    private lateinit var texture: TextureView
    private lateinit var scene: DinoScene
    private lateinit var sounds: Sounds
    private var device: CameraDevice? = null
    private var worker: HandlerThread? = null
    private var visible = false

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        volumeControlStream = android.media.AudioManager.STREAM_MUSIC
        sounds = Sounds(this, Progress(this).sound)
        texture = TextureView(this).also { it.surfaceTextureListener = this }
        val backdrop = BitmapFactory.decodeResource(resources, R.drawable.backdrop, BitmapFactory.Options().apply { inScaled = false })
        scene = DinoScene(this, sounds, ownShutter = true, backdrop = backdrop, grab = { it(if (scene.live) texture.getBitmap(330, 440) else null) }, play = ::play)
        setContentView(FrameLayout(this).apply { setBackgroundColor(Color.BLACK); addView(texture); addView(scene); addView(aboutButton()) })
        // only when the size changes: place() itself asks for a layout
        scene.addOnLayoutChangeListener { _, l, t, r, b, ol, ot, or, ob -> if (r - l != or - ol || b - t != ob - ot) place((r - l).toFloat(), (b - t).toFloat()) }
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
        if (code == KeyEvent.KEYCODE_CAMERA) { if (e.repeatCount == 0) scene.shoot(); return true }
        return super.onKeyDown(code, e)
    }
    override fun onKeyUp(code: Int, e: KeyEvent): Boolean = code == KeyEvent.KEYCODE_CAMERA || super.onKeyUp(code, e)

    // ------------------------------------------------------------ about: credits, licence, source
    private fun aboutButton() = TextView(this).apply {
        text = "About"; textSize = 14f; setTextColor(Color.rgb(200, 196, 188))
        val p = (18 * resources.displayMetrics.density).toInt(); setPadding(p, p, p, p)
        layoutParams = FrameLayout.LayoutParams(FrameLayout.LayoutParams.WRAP_CONTENT, FrameLayout.LayoutParams.WRAP_CONTENT, Gravity.BOTTOM or Gravity.END).apply { bottomMargin = 2 * p }      // clear of the system's swipe area
        setOnClickListener { about() }
    }

    private fun dialog() = AlertDialog.Builder(this, android.R.style.Theme_DeviceDefault_Dialog_Alert)

    private fun about() {
        Log.i(TAG, "about")
        val version = packageManager.getPackageInfo(packageName, 0).versionName
        dialog().setTitle("Rawr Doom $version").setMessage(assets.open("about.txt").bufferedReader().use { it.readText() })
            .setPositiveButton("Close", null)
            .setNeutralButton("Licence") { _, _ -> dialog().setTitle("GNU General Public License").setMessage(assets.open("LICENSE.txt").bufferedReader().use { it.readText() }).setPositiveButton("Close", null).show() }
            .setNegativeButton("Source code") { _, _ -> try { startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(SOURCE))) } catch (e: ActivityNotFoundException) { Log.w(TAG, "no browser", e) } }
            .show()
    }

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

    /** A 3:4 picture near the top, the shutter in the middle under it. */
    private fun place(w: Float, h: Float) {
        val vh = minOf(w * 4 / 3, h * .72f); val vw = vh * 3 / 4; val top = (h * .09f).coerceAtMost((h - vh) / 2)
        val picture = RectF((w - vw) / 2, top, (w + vw) / 2, top + vh)
        texture.layoutParams = FrameLayout.LayoutParams(vw.toInt(), vh.toInt()).apply { leftMargin = picture.left.toInt(); topMargin = picture.top.toInt() }
        texture.post { texture.requestLayout() }
        scene.place(picture, w / 2, (picture.bottom + h) / 2, w * .1f)
    }

    private companion object { const val TAG = "RawrDoom"; const val SOURCE = "https://github.com/apos-fandango/rawr-doom" }
}
