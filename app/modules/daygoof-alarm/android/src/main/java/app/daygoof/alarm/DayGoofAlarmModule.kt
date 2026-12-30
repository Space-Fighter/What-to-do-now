package app.daygoof.alarm

import android.app.AlarmManager
import android.app.KeyguardManager
import android.app.NotificationManager
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.os.PowerManager
import android.provider.Settings
import androidx.core.app.NotificationManagerCompat
import expo.modules.kotlin.modules.Module
import expo.modules.kotlin.modules.ModuleDefinition
import expo.modules.kotlin.records.Field
import expo.modules.kotlin.records.Record

/** The shape TypeScript sends. */
class AlarmRecord : Record {
  @Field val id: String = ""
  @Field val day: String = ""
  @Field val time: String = ""
  @Field val title: String = ""
  @Field val sentence: String = ""
  @Field val voice: String? = null
  @Field val rate: Double = 1.0
  @Field val sound: String = PHONE_SOUND
  @Field val spoken: String? = null

  fun toAlarm() = Alarm(id, day, time, title, sentence, voice, rate.toFloat(), sound, spoken)
}

/** The bridge: these are the functions that TypeScript can call. */
class DayGoofAlarmModule : Module() {
  private val context: Context
    get() = requireNotNull(appContext.reactContext) { "The app is closing" }

  override fun definition() = ModuleDefinition {
    Name("DayGoofAlarm")

    AsyncFunction("setAll") { alarms: List<AlarmRecord> ->
      AlarmClock(context).setAll(alarms.map { it.toAlarm() })
    }
    AsyncFunction("snooze") { alarm: AlarmRecord, minutes: Double ->
      AlarmClock(context).snooze(alarm.toAlarm(), minutes)
    }
    AsyncFunction("stopRinging") { id: String ->
      AlarmClock(context).forget(id)
      // Answering an old alarm must not silence a newer one.
      if (AlarmService.ringing == id) context.stopService(Intent(context, AlarmService::class.java))
      Unit
    }
    // If Android had closed the app, it forgets which screen the alarm asked for. So we ask the service.
    AsyncFunction("takeOpened") { -> AlarmService.ringing }

    AsyncFunction("playSound") { sound: String -> Preview.play(context, sound) }
    AsyncFunction("stopSound") { -> Preview.stop() }

    // The app may open over the lock screen. After an answer it goes away again.
    AsyncFunction("leaveIfLocked") { ->
      if (context.getSystemService(KeyguardManager::class.java).isKeyguardLocked) {
        appContext.currentActivity?.let { screen -> screen.runOnUiThread { screen.moveTaskToBack(true) } }
      }
      Unit
    }

    /** What could stop an alarm from ringing? An empty list is good. */
    AsyncFunction("problems") { -> problems() }
    AsyncFunction("fix") { problem: String -> fix(problem) }
  }

  private fun problems(): List<String> = buildList {
    if (!NotificationManagerCompat.from(context).areNotificationsEnabled()) add("notifications")
    if (Build.VERSION.SDK_INT >= 31 &&
      !context.getSystemService(AlarmManager::class.java).canScheduleExactAlarms()) add("exact")
    if (Build.VERSION.SDK_INT >= 34 &&
      !context.getSystemService(NotificationManager::class.java).canUseFullScreenIntent()) add("fullScreen")
    if (!context.getSystemService(PowerManager::class.java)
        .isIgnoringBatteryOptimizations(context.packageName)) add("battery")
  }

  private fun fix(problem: String) {
    val mine = Uri.parse("package:${context.packageName}")
    val page = when {
      problem == "exact" && Build.VERSION.SDK_INT >= 31 ->
        Intent(Settings.ACTION_REQUEST_SCHEDULE_EXACT_ALARM, mine)
      problem == "fullScreen" && Build.VERSION.SDK_INT >= 34 ->
        Intent(Settings.ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT, mine)
      problem == "battery" ->
        Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, mine)
      else -> Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, mine)
    }
    context.startActivity(page.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
  }
}
