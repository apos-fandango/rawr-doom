package com.rawr.doom

import android.content.Context
import android.media.AudioAttributes
import android.media.SoundPool

/** Plays the engine's sounds. The order follows RD_SND_* in native/rawr/rd_game.h. */
class Sounds(context: Context) {
    private val pool = SoundPool.Builder().setMaxStreams(10).setAudioAttributes(
        AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_GAME).setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build()
    ).build()
    private val ids = intArrayOf(
        R.raw.shutter, R.raw.phone, R.raw.wide, R.raw.burst, R.raw.rawr1, R.raw.rawr2, R.raw.rawr3, R.raw.trike1, R.raw.trike2,
        R.raw.caught, R.raw.bump, R.raw.pickup, R.raw.empty, R.raw.won, R.raw.lock, R.raw.gate, R.raw.rawr4, R.raw.paper
    ).map { pool.load(context, it, 1) }

    fun play(id: Int, volume: Float = 1f, pan: Float = 0f) {
        if (id !in 1..ids.size) return
        val l = volume * (1f - pan.coerceAtLeast(0f)); val r = volume * (1f + pan.coerceAtMost(0f))
        pool.play(ids[id - 1], l.coerceIn(0f, 1f), r.coerceIn(0f, 1f), 1, 0, 1f)
    }

    /** A sound as Engine.sound() packs it. */
    fun playPacked(p: Int) = play(p and 255, ((p shr 8) and 255) / 8f, (((p shr 16) and 255) - 128) / 160f)
    fun release() = pool.release()

    companion object { const val SHUTTER = 1; const val RAWR = 5; const val LOCK = 15 }
}
