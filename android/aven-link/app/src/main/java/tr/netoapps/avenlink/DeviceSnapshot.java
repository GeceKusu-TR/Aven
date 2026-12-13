package tr.netoapps.avenlink;

import android.app.ActivityManager;
import android.content.Context;
import android.os.BatteryManager;

import org.json.JSONObject;

public final class DeviceSnapshot {
    private DeviceSnapshot() {
    }

    public static JSONObject read(Context context, JSONObject media) throws Exception {
        JSONObject snapshot = new JSONObject();
        BatteryInfo battery = readBattery(context);
        ActivityManager.MemoryInfo memoryInfo = new ActivityManager.MemoryInfo();
        ActivityManager activityManager =
                (ActivityManager) context.getSystemService(Context.ACTIVITY_SERVICE);
        if (activityManager != null) {
            activityManager.getMemoryInfo(memoryInfo);
        }
        snapshot.put("device_id", "");
        snapshot.put("battery_percent", battery.percentage);
        snapshot.put("charging", battery.charging);
        snapshot.put("ram_total_bytes", memoryInfo.totalMem);
        snapshot.put("ram_available_bytes", memoryInfo.availMem);
        if (media != null) {
            snapshot.put("media", media);
        }
        return snapshot;
    }

    public static int batteryPercent(Context context) {
        return readBattery(context).percentage;
    }

    private static BatteryInfo readBattery(Context context) {
        BatteryManager batteryManager =
                (BatteryManager) context.getSystemService(Context.BATTERY_SERVICE);
        if (batteryManager == null) {
            return new BatteryInfo(0, false);
        }
        int capacity = batteryManager.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY);
        int status = batteryManager.getIntProperty(BatteryManager.BATTERY_PROPERTY_STATUS);
        int percentage = capacity == Integer.MIN_VALUE
                ? 0
                : Math.max(0, Math.min(100, capacity));
        boolean charging = status == BatteryManager.BATTERY_STATUS_CHARGING
                || status == BatteryManager.BATTERY_STATUS_FULL;
        return new BatteryInfo(percentage, charging);
    }

    private static final class BatteryInfo {
        private final int percentage;
        private final boolean charging;

        private BatteryInfo(int percentage, boolean charging) {
            this.percentage = percentage;
            this.charging = charging;
        }
    }
}
