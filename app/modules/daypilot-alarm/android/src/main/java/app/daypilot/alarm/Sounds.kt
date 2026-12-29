package app.daypilot.alarm

import android.content.Context
import android.media.AudioAttributes
import android.media.MediaPlayer
import android.media.RingtoneManager
import android.net.Uri

const val PHONE_SOUND = "phone"

/** Where a sound is. "phone" is the alarm tone I chose in the phone's own settings. */
fun soundUri(context: Context, sound: String): Uri? {
  val file = when (sound) {
    PHONE_SOUND -> return RingtoneManager.getActualDefaultRingtoneUri(context, RingtoneManager.TYPE_ALARM)
    "bell" -> R.raw.sound_bell
    "gong" -> R.raw.sound_gong
    "old" -> R.raw.sound_old
    "tick" -> R.raw.sound_tick
    else -> R.raw.daypilot_ring
  }
  return Uri.parse("android.resource://${context.packageName}/$file")
}

/** Plays one sound for the list in Settings, as loud as the alarm would be. */
object Preview {
  private const val LONGEST = 12_000
  private var player: MediaPlayer? = null

  /** Answers how long it plays, in milliseconds. 0 means that it can't be played. */
  @Synchronized fun play(context: Context, sound: String): Int {
    stop()
    val uri = soundUri(context, sound) ?: soundUri(context, "") ?: return 0
    val next = MediaPlayer()
    return try {
      next.setAudioAttributes(AudioAttributes.Builder()
        .setUsage(AudioAttributes.USAGE_ALARM)
        .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build())
      next.setDataSource(context, uri)
      next.prepare()
      next.start()
      player = next
      next.duration.let { if (it <= 0) LONGEST else minOf(it, LONGEST) }
    } catch (e: Exception) {
      next.release()
      0
    }
  }

  @Synchronized fun stop() {
    player?.release()
    player = null
  }
}
