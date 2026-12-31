package de.fotobox.terminal;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.net.wifi.WifiInfo;
import android.net.wifi.WifiManager;
import android.os.BatteryManager;
import android.os.Build;
import android.widget.RemoteViews;

public final class SystemStatusWidget extends AppWidgetProvider {
    private static final String REFRESH = "de.fotobox.terminal.REFRESH_SYSTEM_STATUS";

    @Override
    public void onUpdate(Context context, AppWidgetManager manager, int[] widgetIds) {
        RemoteViews views = new RemoteViews(context.getPackageName(), R.layout.system_status_widget);
        views.setTextViewText(R.id.battery_status, batteryStatus(context));
        views.setTextViewText(R.id.network_status, wifiStatus(context));
        Intent refresh = new Intent(context, SystemStatusWidget.class).setAction(REFRESH);
        int flags = Build.VERSION.SDK_INT >= Build.VERSION_CODES.M ? PendingIntent.FLAG_IMMUTABLE : 0;
        views.setOnClickPendingIntent(R.id.status_widget, PendingIntent.getBroadcast(context, 0, refresh, flags));
        manager.updateAppWidget(widgetIds, views);
    }

    @Override
    public void onReceive(Context context, Intent intent) {
        super.onReceive(context, intent);
        String action = intent.getAction();
        if (REFRESH.equals(action) || Intent.ACTION_POWER_CONNECTED.equals(action)
                || Intent.ACTION_POWER_DISCONNECTED.equals(action) || Intent.ACTION_BATTERY_LOW.equals(action)
                || Intent.ACTION_BATTERY_OKAY.equals(action) || WifiManager.NETWORK_STATE_CHANGED_ACTION.equals(action)) {
            AppWidgetManager manager = AppWidgetManager.getInstance(context);
            int[] ids = manager.getAppWidgetIds(new ComponentName(context, SystemStatusWidget.class));
            if (ids.length > 0) {
                onUpdate(context, manager, ids);
            }
        }
    }

    private static String batteryStatus(Context context) {
        Intent battery = context.registerReceiver(null, new IntentFilter(Intent.ACTION_BATTERY_CHANGED));
        if (battery == null) {
            return "Akku: unbekannt";
        }
        int level = battery.getIntExtra(BatteryManager.EXTRA_LEVEL, -1);
        int scale = battery.getIntExtra(BatteryManager.EXTRA_SCALE, 0);
        String charge = level >= 0 && scale > 0 ? Math.round(100f * level / scale) + " %" : "unbekannt";
        int status = battery.getIntExtra(BatteryManager.EXTRA_STATUS, BatteryManager.BATTERY_STATUS_UNKNOWN);
        int source = battery.getIntExtra(BatteryManager.EXTRA_PLUGGED, 0);
        String power;
        if (status == BatteryManager.BATTERY_STATUS_FULL) {
            power = "voll";
        } else if (status == BatteryManager.BATTERY_STATUS_CHARGING) {
            power = "lädt";
        } else if (source != 0) {
            power = "lädt nicht";
        } else {
            power = "Akkubetrieb";
        }
        return "Akku: " + charge + (source == BatteryManager.BATTERY_PLUGGED_USB ? " · USB" : "") + " · " + power;
    }

    private static String wifiStatus(Context context) {
        WifiManager wifi = (WifiManager) context.getApplicationContext().getSystemService(Context.WIFI_SERVICE);
        if (wifi == null || !wifi.isWifiEnabled()) {
            return "WLAN: aus";
        }
        WifiInfo info = wifi.getConnectionInfo();
        int address = info == null ? 0 : info.getIpAddress();
        if (address == 0) {
            return "WLAN: nicht verbunden";
        }
        String ssid = info.getSSID();
        if (ssid == null || WifiManager.UNKNOWN_SSID.equals(ssid)) {
            ssid = "verbunden";
        } else if (ssid.length() >= 2 && ssid.startsWith("\"") && ssid.endsWith("\"")) {
            ssid = ssid.substring(1, ssid.length() - 1);
        }
        String ip = (address & 255) + "." + ((address >>> 8) & 255) + "."
                + ((address >>> 16) & 255) + "." + ((address >>> 24) & 255);
        return "WLAN: " + ssid + " · " + ip;
    }
}
