Pod::Spec.new do |s|
  s.name           = 'DayGoofEyes'
  s.version        = '1.0.0'
  s.summary        = 'Reads the words in a photo'
  s.author         = 'DayGoof'
  s.homepage       = 'https://github.com/Space-Fighter/What-to-do-now'
  s.license        = 'MIT'
  s.platforms      = { :ios => '16.4' }
  s.source         = { :path => '.' }
  s.static_framework = true
  s.swift_version  = '5.9'
  s.dependency 'ExpoModulesCore'
  s.source_files   = '*.swift'
end
