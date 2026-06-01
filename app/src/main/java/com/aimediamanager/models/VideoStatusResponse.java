package com.aimediamanager.models;

public class VideoStatusResponse extends BaseResponse {
    public VideoStatusData data;

    public static class VideoStatusData {
        public String job_id;
        public String status;
        public int progress;
        public String video_path;
        public String error;
    }
}