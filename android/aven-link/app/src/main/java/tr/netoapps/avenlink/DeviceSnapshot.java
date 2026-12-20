package tr.netoapps.avenlink;

import android.app.ActivityManager;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.os.BatteryManager;

import org.json.JSONObject;

public final class DeviceSnapshot {
    private DeviceSnapshot() {
    }

    public static JSONObject read(Context context, JSONObject media) throws Exception {
        JSONObject snapshot = new JSONObject();
        Intent battery = context.registerReceiver(
                null,
                new IntentFilter(Intent.ACTION_BATTERY_CHANGED)
        );
        int percentage = 0;
        boolean charging = false;
        if (battery != null) {
            int level = battery.getIntExtra(BatteryManager.EXTRA_LEVEL, -1);
            int scale = battery.getIntExtra(BatteryManager.EXTRA_SCALE, -1);
            if (level >= 0 && scale > 0) {
                percentage = Math.round(level * 100f / scale);
            }
            int status = battery.getIntExtra(BatteryManager.EXTRA_STATUS, -1);
            charging = status == BatteryManager.BATTERY_STATUS_CHARGING
                    || status == BatteryManager.BATTERY_STATUS_FULL;
        }
        ActivityManager.MemoryInfo memoryInfo = new ActivityManager.MemoryInfo();
        ActivityManager activityManager =
                (ActivityManager) context.getSystemService(Context.ACTIVITY_SERVICE);
        if (activityManager != null) {
            activityManager.getMemoryInfo(memoryInfo);
        }
        snapshot.put("device_id", "");
        snapshot.put("battery_percent", Math.max(0, Math.min(100, percentage)));
        snapshot.put("charging", charging);
        snapshot.put("ram_total_bytes", memoryInfo.totalMem);
        snapshot.put("ram_available_bytes", memoryInfo.availMem);
        if (media != null) {
            snapshot.put("media", media);
        }
        return snapshot;
    }
}
