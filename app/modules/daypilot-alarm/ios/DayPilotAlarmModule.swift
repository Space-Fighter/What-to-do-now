import AVFoundation
import ExpoModulesCore
import UIKit
import UserNotifications

/// The shape TypeScript sends.
struct AlarmRecord: Record {
  @Field var id: String = ""
  @Field var day: String = ""
  @Field var time: String = ""
  @Field var title: String = ""
  @Field var sentence: String = ""
  @Field var voice: String?
  @Field var rate: Double = 1
  @Field var sound: String = "phone"

  /// 2026-12-28 and 09:00 become one exact moment in the phone's time zone.
  var date: Date? {
    let format = DateFormatter()
    format.locale = Locale(identifier: "en_US_POSIX")
    format.dateFormat = "yyyy-MM-dd HH:mm"
    return format.date(from: "\(day) \(time)")
  }
}

/// Two ways to ring. The phone's iOS version decides which one is used.
protocol AlarmClock {
  func askPermission() async -> Bool
  func setAll(_ alarms: [AlarmRecord]) async throws
  func snooze(_ alarm: AlarmRecord, until: Date) async throws
  func stopRinging(_ id: String) async
}

/// The bridge: these are the functions that TypeScript can call.
public class DayPilotAlarmModule: Module {
  private let clock: AlarmClock = {
    if #available(iOS 26.0, *) { return AppleAlarmClock() }
    return RepeatingRing()
  }()

  private var preview: AVAudioPlayer?

  public func definition() -> ModuleDefinition {
    Name("DayPilotAlarm")

    AsyncFunction("setAll") { (alarms: [AlarmRecord]) async throws in
      try await self.clock.setAll(alarms)
    }
    AsyncFunction("snooze") { (alarm: AlarmRecord, minutes: Int) async throws in
      try await self.clock.snooze(alarm, until: Date().addingTimeInterval(Double(minutes) * 60))
    }
    AsyncFunction("stopRinging") { (id: String) async in
      await self.clock.stopRinging(id)
    }

    /// Which alarm opened the app? Answers once, then forgets.
    AsyncFunction("takeOpened") { () -> String? in
      let id = UserDefaults.standard.string(forKey: openedKey)
      UserDefaults.standard.removeObject(forKey: openedKey)
      return id
    }

    /// Plays one sound for the list in Settings. Answers how long it takes, in milliseconds.
    AsyncFunction("playSound") { (sound: String) -> Int in
      guard let file = Bundle.main.url(forResource: "\(sound)_short", withExtension: "wav"),
            let player = try? AVAudioPlayer(contentsOf: file) else { return 0 }
      try? AVAudioSession.sharedInstance().setCategory(.playback)
      player.play()
      self.preview = player
      return Int(player.duration * 1000)
    }
    AsyncFunction("stopSound") { () in
      self.preview?.stop()
      self.preview = nil
    }
    // An iPhone app can't open over the lock screen, so there is nothing to leave.
    AsyncFunction("leaveIfLocked") { () in }

    /// What could stop an alarm from ringing? An empty list is good.
    AsyncFunction("problems") { () async -> [String] in
      await self.clock.askPermission() ? [] : ["notifications"]
    }
    AsyncFunction("fix") { (_: String) in
      if let page = URL(string: UIApplication.openSettingsURLString) {
        UIApplication.shared.open(page)
      }
    }.runOnQueue(.main)
  }
}

let openedKey = "daypilot.openedAlarm"
