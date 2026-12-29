# sherpa-onnx is written in C++ and finds these Kotlin classes and fields by their names.
# Without this rule, the release build renames them and "Okay DayPilot" can't start.
-keep class com.k2fsa.sherpa.onnx.** { *; }
