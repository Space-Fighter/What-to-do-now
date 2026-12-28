package app.daypilot.alarm

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import androidx.core.content.ContextCompat

/** Android wakes this at the alarm's time, even if the app is closed. */
class AlarmReceiver : BroadcastReceiver() {
  override fun onReceive(context: Context, intent: Intent) {
    val id = intent.data?.lastPathSegment ?: return
    ContextCompat.startForegroundService(
      context,
      Intent(context, AlarmService::class.java).putExtra("id", id))
  }
}

/** A restart wipes every alarm, so this sets them again. */
class BootReceiver : BroadcastReceiver() {
  override fun onReceive(context: Context, intent: Intent) {
    AlarmClock(context).restore()
  }
}
