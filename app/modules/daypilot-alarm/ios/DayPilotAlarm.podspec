Pod::Spec.new do |s|
  s.name           = 'DayPilotAlarm'
  s.version        = '1.0.0'
  s.summary        = 'Rings the alarms of DayPilot'
  s.author         = 'DayPilot'
  s.homepage       = 'https://github.com/Space-Fighter/What-to-do-now'
  s.license        = 'MIT'
  s.platforms      = { :ios => '16.4' }
  s.source         = { :path => '.' }
  s.static_framework = true
  s.swift_version  = '5.9'
  s.dependency 'ExpoModulesCore'
  s.weak_frameworks = 'AlarmKit', 'AppIntents'
  s.source_files   = '*.swift'
  s.resources      = '*.wav'
end
