package com.aimediamanager.models;

import java.util.List;

public class GeneratedHistoryResponse extends BaseResponse {

    public Data data;

    public static class Data {
        public List<GeneratedEntry> history;
    }
}