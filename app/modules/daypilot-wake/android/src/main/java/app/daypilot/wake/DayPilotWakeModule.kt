package app.daypilot.wake

import android.content.Context
import android.content.Intent
import androidx.core.content.ContextCompat
import expo.modules.kotlin.modules.Module
import expo.modules.kotlin.modules.ModuleDefinition

/** The bridge: these are the functions that TypeScript can call. */
class DayPilotWakeModule : Module() {
  private val context: Context
    get() = requireNotNull(appContext.reactContext) { "The app is closing" }

  override fun definition() = ModuleDefinition {
    Name("DayPilotWake")

    // Android allows a microphone service to start only while the app is open.
    AsyncFunction("start") { onlyCharging: Boolean ->
      ContextCompat.startForegroundService(
        context, Intent(context, WakeService::class.java).putExtra("onlyCharging", onlyCharging))
      Unit
    }
    AsyncFunction("stop") { ->
      context.stopService(Intent(context, WakeService::class.java))
      Unit
    }
    AsyncFunction("pause") { -> WakeService.pause() }
    AsyncFunction("resume") { -> WakeService.resume() }
    AsyncFunction("takeWoken") { -> WakeService.takeWoken() }
  }
}
