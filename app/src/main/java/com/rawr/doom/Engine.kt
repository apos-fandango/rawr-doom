package com.rawr.doom

import android.content.Context
import android.graphics.Bitmap
import java.io.File

/** The Doom engine. It lives once per app process and is only used from the game thread. */
object Engine {
    init { System.loadLibrary("rawrdoom") }

    private var started = false

    external fun start(wad: String, dir: String)
    external fun input(forward: Float, side: Float, turnDegrees: Float, focus: Boolean, hold: Boolean)
    external fun shoot()
    external fun nextCamera(direction: Int)
    external fun selectCamera(slot: Int)
    /** 1 opens the map, 0 closes it, -1 switches. */
    external fun map(open: Int)
    external fun restart()
    external fun step(): Int
    external fun draw(bitmap: Bitmap)
    external fun state(out: IntArray)
    external fun sound(): Int

    fun ensureStarted(context: Context) {
        if (started) { restart(); return }
        val wad = File(context.filesDir, "rawr.wad")
        context.assets.open("rawr.wad").use { i -> wad.outputStream().use { i.copyTo(it) } }
        start(wad.path, context.filesDir.path)
        started = true
    }
}
