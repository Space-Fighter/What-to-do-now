package app.daygoof.alarm

import android.app.AlarmManager
import android.app.AlarmManager.AlarmClockInfo
import android.app.PendingIntent
import android.app.PendingIntent.FLAG_IMMUTABLE
import android.app.PendingIntent.FLAG_UPDATE_CURRENT
import android.content.Context
import android.content.Intent
import android.net.Uri
import org.json.JSONArray
import org.json.JSONObject
import java.time.LocalDateTime
import java.time.ZoneId

/** One alarm. `day` and `time` are the clock on the wall, so 09:00 stays 09:00 after travelling. */
data class Alarm(
  val id: String, val day: String, val time: String, val title: String,
  val sentence: String, val voice: String?, val rate: Float, val sound: String = PHONE_SOUND,
  val spoken: String? = null,  // a file with the sentence in the natural voice
  val snoozedUntil: Long = 0,
) {
  fun ringAt(): Long =
    if (snoozedUntil > 0) snoozedUntil
    else LocalDateTime.parse("${day}T$time")
      .atZone(ZoneId.systemDefault()).toInstant().toEpochMilli()

  fun toJson(): JSONObject = JSONObject()
    .put("id", id).put("day", day).put("time", time).put("title", title)
    .put("sentence", sentence).put("voice", voice).put("rate", rate.toDouble()).put("sound", sound).put("spoken", spoken)
    .put("snoozedUntil", snoozedUntil)

  companion object {
    fun fromJson(o: JSONObject) = Alarm(
      o.getString("id"), o.getString("day"), o.getString("time"), o.getString("title"),
      o.getString("sentence"), if (o.isNull("voice")) null else o.getString("voice"),
      o.optDouble("rate", 1.0).toFloat(), o.optString("sound", PHONE_SOUND),
      if (o.isNull("spoken")) null else o.getString("spoken"), o.optLong("snoozedUntil"))
  }
}

private const val RECENT = 15 * 60_000L

// The app and the restart code can both change the list, so they take turns.
private val LOCK = Any()

/** Hands our alarms to Android, and remembers them so they can be set again after a restart. */
class AlarmClock(private val context: Context) {
  private val alarms = context.getSystemService(AlarmManager::class.java)
  // This storage can be read even before the phone is unlocked for the first time.
  private val storage = context.createDeviceProtectedStorageContext()
    .getSharedPreferences("alarms", Context.MODE_PRIVATE)

  /** Replaces the planned alarms. Two kinds stay: snoozed ones, and one that is ringing now. */
  fun setAll(planned: List<Alarm>) = synchronized(LOCK) {
    val now = System.currentTimeMillis()
    val keep = saved().filter { it.snoozedUntil > now || it.ringAt() in now - RECENT..now }
    saved().filter { it !in keep }.forEach(::cancel)

    val new = planned.filter { p -> keep.none { it.id == p.id } }
    save(keep + new)
    new.forEach(::set)
  }

  fun snooze(alarm: Alarm, minutes: Double) = synchronized(LOCK) {
    val later = alarm.copy(snoozedUntil = System.currentTimeMillis() + (minutes * 60_000).toLong())
    save(saved().filter { it.id != alarm.id } + later)
    set(later)
  }

  fun forget(id: String) = synchronized(LOCK) {
    val (gone, rest) = saved().partition { it.id == id }
    gone.forEach(::cancel)
    save(rest)
  }

  /** After a restart. An alarm that was missed by less than 15 minutes rings now. */
  fun restore() = synchronized(LOCK) {
    val recent = System.currentTimeMillis() - RECENT
    val all = saved()
    all.forEach(::cancel)
    all.filter { it.ringAt() > recent }.forEach(::set)
  }

  fun find(id: String) = synchronized(LOCK) { saved().find { it.id == id } }

  private fun set(alarm: Alarm) {
    val openApp = PendingIntent.getActivity(
      context, 0, alarmScreen(context, null), FLAG_IMMUTABLE)
    try {
      alarms.setAlarmClock(AlarmClockInfo(alarm.ringAt(), openApp), ring(alarm))
    } catch (e: SecurityException) {
      // Exact alarms were switched off in Settings. Late is better than never.
      alarms.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, alarm.ringAt(), ring(alarm))
    }
  }

  private fun cancel(alarm: Alarm) = alarms.cancel(ring(alarm))

  private fun ring(alarm: Alarm) = PendingIntent.getBroadcast(
    context, 0,
    Intent(context, AlarmReceiver::class.java)
      .setData(Uri.parse("daygoof://ring/${alarm.id}")),
    FLAG_UPDATE_CURRENT or FLAG_IMMUTABLE)

  private fun saved(): List<Alarm> {
    val list = JSONArray(storage.getString("list", "[]"))
    return List(list.length()) { Alarm.fromJson(list.getJSONObject(it)) }
  }

  private fun save(all: List<Alarm>) {
    storage.edit().putString("list", JSONArray(all.map { it.toJson() }).toString()).commit()
  }
}

/** Opens the app: on the alarm screen if there is an id, otherwise on Today. */
fun alarmScreen(context: Context, id: String?): Intent =
  Intent(Intent.ACTION_VIEW, Uri.parse(if (id == null) "daygoof:///" else "daygoof:///alarm?id=$id"))
    .setPackage(context.packageName)
    .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP)
