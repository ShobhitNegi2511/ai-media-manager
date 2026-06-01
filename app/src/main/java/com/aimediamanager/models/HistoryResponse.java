package com.aimediamanager.models;

import java.util.List;

public class HistoryResponse extends BaseResponse {

    public Data data;

    public static class Data {
        public List<SearchEntry> searches;
    }
}