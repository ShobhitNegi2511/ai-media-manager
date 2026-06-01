package com.aimediamanager.utils;

import android.content.Context;
import android.content.SharedPreferences;

public class PreferencesManager {

    private static final String PREF_NAME = "AI_Media_Manager";
    private static final String KEY_IP    = "server_ip";
    private static final String KEY_PORT  = "server_port";

    private final SharedPreferences prefs;

    public PreferencesManager(Context context) {
        prefs = context.getSharedPreferences(PREF_NAME, Context.MODE_PRIVATE);
    }

    public void saveServerConfig(String ip, int port) {
        prefs.edit()
                .putString(KEY_IP, ip)
                .putInt(KEY_PORT, port)
                .apply();
    }

    public String getServerIp() {
        return prefs.getString(KEY_IP, "192.168.1.100");
    }

    public int getServerPort() {
        return prefs.getInt(KEY_PORT, 5000);
    }

    public boolean hasServerConfig() {
        return prefs.contains(KEY_IP);
    }
}