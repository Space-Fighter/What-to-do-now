package app.daygoof.voice

import android.media.AudioAttributes
import android.media.AudioFormat
import android.media.AudioTrack
import java.util.concurrent.LinkedBlockingQueue
import kotlin.concurrent.thread

/**
 * Speaks sentences one after the other. One thread makes the sound of the next sentence while
 * another plays this one, so there is no pause between them.
 */
class Mouth(private val engine: Engine, private val inTalk: () -> Boolean, private val said: (String) -> Unit) {
  private class Words(val id: String, val text: String, val voice: Int, val speed: Float, val round: Int)
  private class Ready(val id: String, val sound: Engine.Sound?, val round: Int)

  private val toMake = LinkedBlockingQueue<Words>()
  private val toPlay = LinkedBlockingQueue<Ready>(3)
  @Volatile private var round = 0  // "hush" starts a new round, and older sentences are dropped
  @Volatile private var loudness = 1f

  init {
    thread(name = "voice-make", isDaemon = true) {
      while (true) {
        val words = toMake.take()
        val sound = if (words.round != round) null
          else runCatching { engine.speak(words.text, words.voice, words.speed) }.getOrNull()
        toPlay.put(Ready(words.id, sound, words.round))
      }
    }
    thread(name = "voice-play", isDaemon = true, priority = Thread.MAX_PRIORITY) { playAll() }
  }

  fun speak(id: String, text: String, voice: Int, speed: Float) = toMake.put(Words(id, text, voice, speed, round))

  fun hush() { round++; loudness = 1f }

  /** Quieter while I may be interrupting. */
  fun duck(on: Boolean) { loudness = if (on) 0.15f else 1f }

  private fun playAll() {
    var track: AudioTrack? = null
    var talk = false
    while (true) {
      val next = toPlay.take()
      val sound = next.sound
      if (sound != null && next.round == round) {
        if (track == null || talk != inTalk()) {
          track?.release()
          talk = inTalk()
          track = open(sound.rate, talk)
        }
        if (play(track, sound, next.round)) { track.release(); track = null }
      }
      said(next.id)
      if (toPlay.isEmpty() && toMake.isEmpty()) { track?.release(); track = null }
    }
  }

  /** Answers yes if the track has ended, so the next sentence needs a new one. */
  private fun play(track: AudioTrack, sound: Engine.Sound, mine: Int): Boolean {
    val piece = sound.rate / 25  // 40 ms, so "hush" works at once
    var at = 0
    val began = track.playbackHeadPosition
    track.play()
    while (at < sound.samples.size && mine == round) {
      track.setVolume(loudness)
      val count = track.write(sound.samples, at, minOf(piece, sound.samples.size - at), AudioTrack.WRITE_BLOCKING)
      if (count <= 0) return true
      at += count
    }
    if (mine != round) { track.pause(); track.flush(); return true }
    // Written isn't heard yet. Only the last sentence waits, so the others stay close together.
    if (toPlay.isNotEmpty() || toMake.isNotEmpty()) return false
    track.stop()
    val until = System.currentTimeMillis() + 1_500
    while (mine == round && track.playbackHeadPosition < began + sound.samples.size && System.currentTimeMillis() < until) Thread.sleep(15)
    return true
  }

  private fun open(rate: Int, talk: Boolean): AudioTrack {
    val size = AudioTrack.getMinBufferSize(rate, AudioFormat.CHANNEL_OUT_MONO, AudioFormat.ENCODING_PCM_FLOAT)
    return AudioTrack.Builder()
      .setAudioAttributes(AudioAttributes.Builder()
        // As in a phone call: then Android takes our own voice out of what the microphone hears.
        .setUsage(if (talk) AudioAttributes.USAGE_VOICE_COMMUNICATION else AudioAttributes.USAGE_MEDIA)
        .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build())
      .setAudioFormat(AudioFormat.Builder().setSampleRate(rate)
        .setEncoding(AudioFormat.ENCODING_PCM_FLOAT).setChannelMask(AudioFormat.CHANNEL_OUT_MONO).build())
      .setBufferSizeInBytes(maxOf(size, rate / 8 * 4))
      .setTransferMode(AudioTrack.MODE_STREAM)
      .build()
  }
}
