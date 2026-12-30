package com.rawr.doom

import android.annotation.SuppressLint
import android.content.Context
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.Path
import android.graphics.RectF
import android.graphics.Typeface
import android.os.SystemClock
import android.util.Log
import android.view.HapticFeedbackConstants
import android.view.KeyEvent
import android.view.MotionEvent
import android.view.SurfaceHolder
import android.view.SurfaceView
import java.util.concurrent.ConcurrentLinkedQueue
import kotlin.math.hypot
import kotlin.math.min

/**
 * The game screen: the 320x200 picture in the middle, the controls in the black bars beside it.
 * Left thumb moves, right thumb turns, the shutter focuses while held and takes the photo when let go.
 */
@SuppressLint("ViewConstructor")
class GameView(context: Context, private val quit: () -> Unit) : SurfaceView(context), SurfaceHolder.Callback {
    private val sounds = Sounds(context)
    private val density = resources.displayMetrics.density
    private var thread: Thread? = null
    @Volatile private var running = false
    @Volatile private var paused = false

    // ------------------------------------------------------------ layout, in pixels
    private var w = 0f; private var h = 0f; private var bar = 0f
    private val picture = RectF()
    private var stickX = 0f; private var stickY = 0f; private var stickR = 0f
    private var topY = 0f; private var mapY = 0f; private var smallR = 0f; private var shutterX = 0f; private var shutterY = 0f; private var shutterR = 0f

    // ------------------------------------------------------------ input, shared with the game thread
    private val lock = Any()
    private var forward = 0f; private var side = 0f; private var turn = 0f
    @Volatile private var touchFocus = false; @Volatile private var touchHold = false
    @Volatile private var keyFocus = false; @Volatile private var keyHold = false; @Volatile private var halfPress = false
    private val commands = ConcurrentLinkedQueue<() -> Unit>()
    private val state = IntArray(11)
    @Volatile private var camera = 1; @Volatile private var owned = 3; @Volatile private var phase = 0
    @Volatile private var mapOpen = false
    @Volatile private var grip = false; @Volatile private var picker = false

    private enum class Role { STICK, TURN, SHUTTER, PAUSE, CAMERA, MAP, CLOSE_MAP, MENU }
    private class Finger(val role: Role, var x: Float, var y: Float, val downX: Float, val downY: Float, val time: Long)
    private val fingers = java.util.concurrent.ConcurrentHashMap<Int, Finger>()
    @Volatile private var baseX = 0f; @Volatile private var baseY = 0f; @Volatile private var knobX = 0f; @Volatile private var knobY = 0f
    @Volatile private var shutterDown = false
    @Volatile private var firstPlay = SystemClock.uptimeMillis()

    init { holder.addCallback(this); isFocusable = true; isFocusableInTouchMode = true; requestFocus() }

    // ------------------------------------------------------------ life cycle
    override fun surfaceCreated(holder: SurfaceHolder) {
        running = true
        thread = Thread(null, ::loop, "game", 8L shl 20).also { it.start() }
    }

    override fun surfaceChanged(holder: SurfaceHolder, format: Int, width: Int, height: Int) {
        w = width.toFloat(); h = height.toFloat()
        val pw = min(h * 1.6f, w * .74f); val ph = pw / 1.6f
        bar = (w - pw) / 2
        picture.set(bar, (h - ph) / 2, bar + pw, (h + ph) / 2)
        stickR = min(bar * .43f, h * .15f); stickX = bar / 2; stickY = h * .72f
        shutterR = stickR; shutterX = w - bar / 2; shutterY = stickY
        smallR = stickR * .5f; topY = h * .14f; mapY = h * .385f
        baseX = stickX; baseY = stickY; knobX = 0f; knobY = 0f
    }

    override fun surfaceDestroyed(holder: SurfaceHolder) {
        running = false
        thread?.join(2000); thread = null
        letGo()
    }

    fun pause() { if (phase == 0) paused = true; letGo() }
    fun release() = sounds.release()

    /** Back: first opens the pause panel, then leaves. */
    fun back(): Boolean { if (mapOpen) { closeMap(); return false }; if (picker) { picker = false; return false }; if (paused || phase != 0) return true; pause(); return false }

    private fun closeMap() { commands += { Engine.map(0) } }

    private fun letGo() {
        synchronized(lock) { forward = 0f; side = 0f; turn = 0f }
        fingers.clear(); touchFocus = false; touchHold = false; keyFocus = false; keyHold = false; halfPress = false; shutterDown = false
        baseX = stickX; baseY = stickY; knobX = 0f; knobY = 0f
    }

    // ------------------------------------------------------------ the game thread
    private fun loop() {
        val pictures = Array(2) { Bitmap.createBitmap(320, 200, Bitmap.Config.ARGB_8888) }
        var n = 0; var last = -1
        Engine.ensureStarted(context.applicationContext)
        Log.i("RawrDoom", "game loop running")
        while (running) {
            val began = SystemClock.uptimeMillis()
            while (true) { (commands.poll() ?: break)() }
            if (!paused) {
                val f: Float; val s: Float; val t: Float
                synchronized(lock) { f = forward; s = side; t = turn; turn = 0f }
                Engine.input(f, s, t, touchFocus || keyFocus || halfPress, touchHold || keyHold)
                val step = Engine.step()
                Engine.state(state)
                camera = state[4]; owned = state[5]; phase = state[6]; mapOpen = state[10] != 0
                while (true) { val p = Engine.sound(); if (p == 0) break; sounds.playPacked(p) }
                fingers.values.toList().firstOrNull { it.role == Role.CAMERA && began - it.time > 350 }?.let { picker = true }
                if (step == last) continue
                last = step; n = 1 - n
                Engine.draw(pictures[n])
            }
            val c = try { holder.lockHardwareCanvas() } catch (e: IllegalStateException) { null }
            if (c != null) try { paint(c, pictures[n]) } finally { holder.unlockCanvasAndPost(c) }
            if (paused) Thread.sleep(40)
        }
    }

    // ------------------------------------------------------------ drawing
    private val pixels = Paint().apply { isFilterBitmap = false; isDither = false }
    private val p = Paint(Paint.ANTI_ALIAS_FLAG)
    private val text = Paint(Paint.ANTI_ALIAS_FLAG).apply { textAlign = Paint.Align.CENTER; typeface = Typeface.DEFAULT_BOLD }
    private val accent = Color.rgb(255, 122, 80); private val light = Color.rgb(240, 236, 228); private val dark = Color.rgb(38, 38, 42); private val grey = Color.rgb(200, 196, 188)
    private val tri = Path()

    private fun ring(c: Canvas, x: Float, y: Float, r: Float, fill: Int, line: Int, width: Float) {
        p.style = Paint.Style.FILL; p.color = fill; c.drawCircle(x, y, r, p)
        p.style = Paint.Style.STROKE; p.color = line; p.strokeWidth = width; c.drawCircle(x, y, r, p); p.style = Paint.Style.FILL
    }
    private fun label(c: Canvas, s: String, x: Float, y: Float, size: Float, color: Int = light, alpha: Int = 255) { text.textSize = size; text.color = color; text.alpha = alpha; c.drawText(s, x, y + size * .36f, text) }

    private fun paint(c: Canvas, pic: Bitmap) {
        c.drawColor(Color.BLACK)
        c.drawBitmap(pic, null, picture, pixels)
        val small = h * .03f; val line = h * .005f
        ring(c, stickX, topY, smallR, dark, grey, line)
        p.color = light; val b = smallR * .13f; val bh = smallR * .42f
        c.drawRect(stickX - b * 2.4f, topY - bh, stickX - b * .7f, topY + bh, p); c.drawRect(stickX + b * .7f, topY - bh, stickX + b * 2.4f, topY + bh, p)
        ring(c, stickX, mapY, smallR, dark, if (mapOpen) accent else grey, line)
        p.style = Paint.Style.STROKE; p.strokeWidth = line * .9f; p.color = if (mapOpen) accent else light; tri.rewind()      // a folded map
        val mw = smallR * .5f; val mh = smallR * .36f; val fold = smallR * .14f
        for (i in 0..3) { val x = stickX - mw + i * mw * 2 / 3; val d = if (i % 2 == 0) -fold / 2 else fold / 2; if (i == 0) tri.moveTo(x, mapY - mh + d) else tri.lineTo(x, mapY - mh + d) }
        for (i in 3 downTo 0) tri.lineTo(stickX - mw + i * mw * 2 / 3, mapY + mh + (if (i % 2 == 0) -fold / 2 else fold / 2)); tri.close(); c.drawPath(tri, p)
        for (i in 1..2) { val x = stickX - mw + i * mw * 2 / 3; val d = if (i % 2 == 0) -fold / 2 else fold / 2; c.drawLine(x, mapY - mh + d, x, mapY + mh + d, p) }
        p.style = Paint.Style.FILL
        ring(c, baseX, baseY, stickR, dark, grey, line)
        for (i in 0..3) { c.save(); c.rotate(i * 90f, baseX, baseY); tri.rewind(); val y = baseY - stickR * .84f; val a = stickR * .1f; tri.moveTo(baseX, y - a); tri.lineTo(baseX - a, y + a * .6f); tri.lineTo(baseX + a, y + a * .6f); tri.close(); p.color = grey; c.drawPath(tri, p); c.restore() }
        ring(c, baseX + knobX, baseY + knobY, stickR * .47f, Color.rgb(120, 60, 42), accent, line)
        val name = NAMES[camera]
        if (grip) { label(c, name, shutterX, topY, h * .045f, accent) } else {
            ring(c, shutterX, topY, smallR, dark, grey, line); label(c, name, shutterX, topY, h * (if (name.length > 4) .024f else .036f), accent)
            val lit = state[8] != 0
            ring(c, shutterX, shutterY, shutterR, dark, if (lit) Color.rgb(110, 236, 120) else light, line * 1.6f)
            p.color = if (shutterDown) Color.rgb(190, 186, 178) else light; c.drawCircle(shutterX, shutterY, shutterR * (if (shutterDown) .7f else .78f), p)
        }
        val age = SystemClock.uptimeMillis() - firstPlay
        if (age < 12000 && !paused && phase == 0 && !mapOpen) {
            val a = (255 * min(1f, (12000 - age) / 1500f)).toInt()
            label(c, "MOVE", stickX, stickY + stickR * 1.25f, small, light, a)
            label(c, "PAUSE", stickX, topY + smallR * 1.5f, small * .8f, light, a); label(c, "MAP", stickX, mapY + smallR * 1.5f, small * .8f, light, a)
            if (!grip) { label(c, "SHUTTER", shutterX, shutterY + shutterR * 1.25f, small, light, a); label(c, "CAMERA", shutterX, topY + smallR * 1.5f, small * .8f, light, a) }
            p.color = Color.argb(a * 120 / 255, 0, 0, 0); val cy = picture.top + picture.height() * .2f
            c.drawRoundRect(picture.centerX() - h * .62f, cy - h * .075f, picture.centerX() + h * .62f, cy + h * .075f, h * .03f, h * .03f, p)
            label(c, "Drag here to turn", picture.centerX(), cy - h * .028f, h * .038f, light, a)
            label(c, if (grip) "Half press until it beeps, then full press. No frame = too far" else "Hold to focus, let go when it beeps. No frame around it = too far", picture.centerX(), cy + h * .03f, h * .032f, Color.rgb(255, 214, 150), a)
        }
        if (picker) for ((i, slot) in ORDER.withIndex()) {
            val y = pickY(i); val has = owned shr slot and 1 == 1
            p.color = if (slot == camera) accent else dark; c.drawRoundRect(w - bar * 1.75f, y - h * .05f, w - bar * 1.05f, y + h * .05f, h * .03f, h * .03f, p)
            label(c, if (has) NAMES[slot] else "?", w - bar * 1.4f, y, h * .036f, if (has) light else Color.rgb(110, 108, 104))
        }
        val total = state[1]
        when {
            phase == 2 -> panel(c, if (state[0] >= total) "All $total caught!" else "You reached the boat!", "${state[0]} of $total caught  ·  ${state[7] / 60}:${"%02d".format(state[7] % 60)}  ·  ${state[9]} photos", "Play again")
            phase == 1 -> panel(c, "Battery empty", "${state[0]} of $total caught", "Try again")
            paused -> panel(c, "Paused", "${state[0]} of $total caught", "Continue")
        }
    }

    private fun pickY(i: Int) = h * .32f + i * h * .125f
    private val button1 = RectF(); private val button2 = RectF(); private val button3 = RectF()
    private fun panel(c: Canvas, title: String, line: String, first: String) {
        p.color = Color.argb(150, 0, 0, 0); c.drawRect(picture, p)
        val x = picture.centerX(); val bw = h * .3f; val bh = h * .058f
        label(c, title, x, h * .25f, h * .085f, Color.rgb(255, 214, 150)); label(c, line, x, h * .35f, h * .04f)
        val three = paused && phase == 0
        button1.set(x - bw, h * .49f - bh, x + bw, h * .49f + bh); button2.set(x - bw, h * .64f - bh, x + bw, h * .64f + bh); button3.set(x - bw, h * .79f - bh, x + bw, h * .79f + bh)
        fun button(r: RectF, s: String, main: Boolean) { p.color = if (main) accent else dark; c.drawRoundRect(r, bh, bh, p); label(c, s, r.centerX(), r.centerY(), h * .042f, if (main) Color.BLACK else light) }
        button(button1, first, true)
        if (three) button(button2, "Restart level", false)
        button(if (three) button3 else button2, "Leave", false)
    }

    private fun menuTap(x: Float, y: Float) {
        val three = paused && phase == 0
        when {
            button1.contains(x, y) -> if (three) paused = false else again()
            button2.contains(x, y) -> if (three) again() else quit()
            three && button3.contains(x, y) -> quit()
        }
    }
    private fun again() { commands += { Engine.restart() }; paused = false; phase = 0 }

    // ------------------------------------------------------------ touch
    @SuppressLint("ClickableViewAccessibility")
    override fun onTouchEvent(e: MotionEvent): Boolean {
        val i = e.actionIndex
        when (e.actionMasked) {
            MotionEvent.ACTION_DOWN, MotionEvent.ACTION_POINTER_DOWN -> down(e.getPointerId(i), e.getX(i), e.getY(i))
            MotionEvent.ACTION_MOVE -> for (k in 0 until e.pointerCount) move(e.getPointerId(k), e.getX(k), e.getY(k))
            MotionEvent.ACTION_UP, MotionEvent.ACTION_POINTER_UP -> up(e.getPointerId(i), e.getX(i), e.getY(i))
            MotionEvent.ACTION_CANCEL -> letGo()
        }
        return true
    }

    private fun near(x: Float, y: Float, cx: Float, cy: Float, r: Float) = hypot(x - cx, y - cy) < r

    private fun down(id: Int, x: Float, y: Float) {
        val now = SystemClock.uptimeMillis()
        val role = when {
            paused || phase != 0 -> Role.MENU
            picker -> {
                for ((k, slot) in ORDER.withIndex()) if (kotlin.math.abs(y - pickY(k)) < h * .06f && x > w - bar * 1.9f && owned shr slot and 1 == 1) commands += { Engine.selectCamera(slot) }
                picker = false; Role.MENU
            }
            near(x, y, stickX, mapY, smallR * 1.35f) -> Role.MAP
            near(x, y, stickX, topY, smallR * 1.35f) -> Role.PAUSE
            mapOpen -> Role.CLOSE_MAP
            !grip && near(x, y, shutterX, topY, smallR * 1.6f) -> Role.CAMERA
            !grip && near(x, y, shutterX, shutterY, shutterR * 1.3f) -> Role.SHUTTER
            x < w * .42f -> Role.STICK
            else -> Role.TURN
        }
        fingers[id] = Finger(role, x, y, x, y, now)
        when (role) {
            Role.STICK -> { baseX = x.coerceAtLeast(stickR); baseY = y.coerceIn(stickR, h - stickR); knobX = 0f; knobY = 0f }
            Role.SHUTTER -> { shutterDown = true; touchFocus = true; touchHold = true; performHapticFeedback(HapticFeedbackConstants.VIRTUAL_KEY) }
            else -> {}
        }
    }

    private fun move(id: Int, x: Float, y: Float) {
        val f = fingers[id] ?: return
        when (f.role) {
            Role.STICK -> {
                var dx = x - baseX; var dy = y - baseY; val d = hypot(dx, dy); val m = stickR * .8f
                if (d > m) { dx *= m / d; dy *= m / d }
                knobX = dx; knobY = dy
                val dead = .12f; val k = min(1f, d / m); val g = if (k < dead) 0f else (k - dead) / (1 - dead) / k
                synchronized(lock) { forward = -dy / m * g; side = dx / m * g }
            }
            Role.TURN, Role.SHUTTER -> synchronized(lock) { turn += (x - f.x) / density * TURN }
            else -> {}
        }
        f.x = x; f.y = y
    }

    private fun up(id: Int, x: Float, y: Float) {
        val f = fingers.remove(id) ?: return
        when (f.role) {
            Role.STICK -> { baseX = stickX; baseY = stickY; knobX = 0f; knobY = 0f; synchronized(lock) { forward = 0f; side = 0f } }
            Role.SHUTTER -> { shutterDown = false; touchHold = false; photo { touchFocus = false } }
            Role.PAUSE -> if (near(x, y, stickX, topY, smallR * 2f)) pause()
            Role.MAP -> commands += { Engine.map(-1) }
            Role.CLOSE_MAP -> closeMap()
            Role.CAMERA -> if (!picker) commands += { Engine.nextCamera(1) }
            Role.MENU -> if (hypot(x - f.downX, y - f.downY) < h * .05f && (paused || phase != 0)) menuTap(x, y)
            Role.TURN -> {}
        }
    }

    /** One photo; the focus is let go a moment later so the picture still counts as focused. */
    private fun photo(done: () -> Unit) {
        if (camera != BURST) { commands += { Engine.shoot() }; postDelayed({ done() }, 120) } else done()
    }

    // ------------------------------------------------------------ volume keys and the Photography Kit grip
    fun key(code: Int, down: Boolean, e: KeyEvent): Boolean {
        val first = down && e.repeatCount == 0
        when (code) {
            KeyEvent.KEYCODE_VOLUME_DOWN, KeyEvent.KEYCODE_VOLUME_UP -> {
                if (paused || phase != 0) return false
                if (mapOpen) { if (first) closeMap(); return true }
                if (first) { keyFocus = true; keyHold = true } else if (!down) { keyHold = false; photo { keyFocus = false } }
            }
            KeyEvent.KEYCODE_CAMERA -> {                                                   // full press
                grip = true
                if (mapOpen) { if (first) closeMap(); return true }
                if (paused || phase != 0) { if (first) { if (phase != 0) again() else paused = false } } else if (first) { keyHold = true; if (camera != BURST) commands += { Engine.shoot() } } else if (!down) keyHold = false
            }
            KeyEvent.KEYCODE_FOCUS -> { grip = true; halfPress = down }                     // half press
            KeyEvent.KEYCODE_ZOOM_IN -> { grip = true; if (first) commands += { Engine.nextCamera(1) } }
            KeyEvent.KEYCODE_ZOOM_OUT -> { grip = true; if (first) commands += { Engine.nextCamera(-1) } }
            else -> return false
        }
        return true
    }

    companion object {
        private const val TURN = .42f                       // degrees per dp of thumb movement
        private const val BURST = 3
        private val NAMES = arrayOf("PHONE", "1x", "0.5x", "BURST")
        private val ORDER = intArrayOf(0, 1, 2, 3)
    }
}
