package com.aimediamanager.models;

import java.util.List;

public class IdeasResponse extends BaseResponse {

    public Data data;

    public static class Data {
        public String topic;
        public List<IdeaItem> ideas;
    }
}