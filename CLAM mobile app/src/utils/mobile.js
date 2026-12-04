import { Capacitor } from "@capacitor/core";
import { App as CapApp } from "@capacitor/app";
import { Camera, CameraResultType, CameraSource } from "@capacitor/camera";
import { LocalNotifications } from "@capacitor/local-notifications";
import { Preferences } from "@capacitor/preferences";
import { SplashScreen } from "@capacitor/splash-screen";
import { StatusBar, Style } from "@capacitor/status-bar";

const TOKEN_KEY = "ma_token";
const USER_KEY = "ma_user";

export function isNativeApp() {
  return Capacitor.isNativePlatform();
}

export async function initNativeShell() {
  if (!isNativeApp()) return;
  try {
    await StatusBar.setStyle({ style: Style.Dark });
    await StatusBar.setBackgroundColor({ color: "#0B1120" });
  } catch {
    // ignore on unsupported devices
  }
  try {
    await SplashScreen.hide();
  } catch {
    // ignore
  }
  try {
    const perm = await LocalNotifications.checkPermissions();
    if (perm.display === "prompt") {
      await LocalNotifications.requestPermissions();
    }
  } catch {
    // ignore
  }
}

export function registerBackButton(navigate, getPathname) {
  if (!isNativeApp()) return () => {};
  const listenerPromise = CapApp.addListener("backButton", ({ canGoBack }) => {
    const path = getPathname();
    const rootPaths = ["/login", "/admin/dashboard", "/manager/dashboard", "/staff/dashboard"];
    if (!rootPaths.includes(path) && canGoBack) {
      navigate(-1);
    } else {
      CapApp.exitApp();
    }
  });
  return () => {
    listenerPromise.then((handle) => handle.remove()).catch(() => {});
  };
}

export async function persistSession(token, user) {
  localStorage.setItem(TOKEN_KEY, token);
  localStorage.setItem(USER_KEY, JSON.stringify(user));
  try {
    await Preferences.set({ key: TOKEN_KEY, value: token });
    await Preferences.set({ key: USER_KEY, value: JSON.stringify(user) });
  } catch {
    // fallback to localStorage on web
  }
}

export async function hydrateSession() {
  let token = localStorage.getItem(TOKEN_KEY);
  let userRaw = localStorage.getItem(USER_KEY);
  if ((!token || !userRaw) && isNativeApp()) {
    try {
      const tRes = await Preferences.get({ key: TOKEN_KEY });
      const uRes = await Preferences.get({ key: USER_KEY });
      if (tRes.value && uRes.value) {
        token = tRes.value;
        userRaw = uRes.value;
        localStorage.setItem(TOKEN_KEY, token);
        localStorage.setItem(USER_KEY, userRaw);
      }
    } catch {
      // ignore
    }
  }
  let user = null;
  if (userRaw) {
    try {
      user = JSON.parse(userRaw);
    } catch {
      user = null;
    }
  }
  return { token, user };
}

export async function clearPersistedSession() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
  try {
    await Preferences.remove({ key: TOKEN_KEY });
    await Preferences.remove({ key: USER_KEY });
  } catch {
    // ignore
  }
}

export async function capturePhotoFile() {
  const photo = await Camera.getPhoto({
    quality: 80,
    allowEditing: false,
    resultType: CameraResultType.Base64,
    source: CameraSource.Prompt,
    promptLabelHeader: "Student / Staff Photo",
    promptLabelPhoto: "Choose from Gallery",
    promptLabelPicture: "Take Photo",
  });
  if (!photo.base64String) {
    throw new Error("No image data returned from camera");
  }
  const fmt = photo.format || "jpeg";
  const byteChars = atob(photo.base64String);
  const byteNums = new Array(byteChars.length);
  for (let i = 0; i < byteChars.length; i++) {
    byteNums[i] = byteChars.charCodeAt(i);
  }
  const blob = new Blob([new Uint8Array(byteNums)], { type: `image/${fmt}` });
  return new File([blob], `capture_${Date.now()}.${fmt}`, { type: `image/${fmt}` });
}

export async function triggerLocalAlert(title, body, id = Date.now() % 100000) {
  if (!isNativeApp()) return;
  try {
    const perm = await LocalNotifications.checkPermissions();
    if (perm.display !== "granted") return;
    await LocalNotifications.schedule({
      notifications: [
        {
          id,
          title,
          body,
          schedule: { at: new Date(Date.now() + 200) },
        },
      ],
    });
  } catch {
    // ignore notification errors
  }
}
