[app]
title = Coin Racing
package.name = coinracing
package.domain = org.dropprompt
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,ttf,txt,md
version = 1.0.0
requirements = python3,kivy
orientation = portrait
fullscreen = 1
android.archs = arm64-v8a, armeabi-v7a
android.minapi = 23
android.api = 35
android.accept_sdk_license = True
android.permissions =
android.allow_backup = False

[buildozer]
log_level = 2
warn_on_root = 1
