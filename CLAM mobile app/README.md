# Music Academy — CLAM Mobile App (Android)

Android mobile application built with **Capacitor 7 + React + Vite + Tailwind CSS**, synchronized directly with the deployed FastAPI backend (`https://music-academy-management-y6qh.vercel.app/api/v1`) and Neon PostgreSQL database.

## App Configuration
- **App Name:** `Music Academy`
- **Application ID:** `com.clam.musicacademy`
- **Backend API:** Configured in `.env.production` (`VITE_API_BASE_URL=https://music-academy-management-y6qh.vercel.app/api/v1`)

## Build Commands
```powershell
cd "d:\CLAM\CLAM mobile app"
npm run build
npx cap sync android

cd android
$env:JAVA_HOME="C:\Program Files\Android\Android Studio\jbr"
.\gradlew.bat assembleDebug
.\gradlew.bat assembleRelease
.\gradlew.bat bundleRelease
```

## Outputs
- **Debug APK:** `android/app/build/outputs/apk/debug/app-debug.apk`
- **Release APK:** `android/app/build/outputs/apk/release/app-release.apk`
- **Play Store AAB:** `android/app/build/outputs/bundle/release/app-release.aab`

## Installing on an Android Phone
1. **Via USB (`adb`):** Enable *USB Debugging* in Developer Options, connect phone, and run:
   ```powershell
   adb install -r "d:\CLAM\CLAM mobile app\android\app\build\outputs\apk\debug\app-debug.apk"
   ```
2. **Direct APK Transfer:** Copy `app-debug.apk` (or signed `app-release.apk`) to your phone, tap it in *Files*, and allow *Install unknown apps* when prompted.
