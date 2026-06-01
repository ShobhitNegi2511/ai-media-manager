package com.aimediamanager.utils;

import android.content.Context;
import android.content.SharedPreferences;

public class Prefs {
    private static final String PREF_FILE   = "aim_prefs";
    private static final String KEY_IP      = "server_ip";
    private static final String KEY_PORT    = "server_port";
    private static final String KEY_DARK    = "dark_mode";
    private static final String KEY_TOPIC   = "last_topic";
    private static final String KEY_HISTORY = "search_history_json";

    private final SharedPreferences sp;

    public Prefs(Context context) {
        sp = context.getApplicationContext()
                    .getSharedPreferences(PREF_FILE, Context.MODE_PRIVATE);
    }

    public String getServerIp()   { return sp.getString(KEY_IP, "192.168.1.100"); }
    public int    getServerPort() { return sp.getInt(KEY_PORT, 5000); }
    public boolean isDarkMode()   { return sp.getBoolean(KEY_DARK, true); }
    public String getLastTopic()  { return sp.getString(KEY_TOPIC, ""); }

    public void setServerIp(String ip)     { sp.edit().putString(KEY_IP, ip).apply(); }
    public void setServerPort(int port)    { sp.edit().putInt(KEY_PORT, port).apply(); }
    public void setDarkMode(boolean dark)  { sp.edit().putBoolean(KEY_DARK, dark).apply(); }
    public void setLastTopic(String topic) { sp.edit().putString(KEY_TOPIC, topic).apply(); }
}
