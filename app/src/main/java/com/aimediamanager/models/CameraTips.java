package com.aimediamanager.models;

import java.util.List;

public class CameraTips {
    public List<String> poses;
    public List<String> lighting;
    public List<String> actions;
    public List<String> hooks;

    public Settings settings;
    public String source;   // ✅ IMPORTANT

    public static class Settings {
        public String fps;
        public String shutter;
        public String resolution;
        public String stabilizer;
        public String focus;
    }
}