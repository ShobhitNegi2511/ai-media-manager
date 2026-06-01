package com.aimediamanager.models;

import java.util.List;

public class TrendsResponse extends BaseResponse {

    public Data data;
    public TrendMeta meta;

    public static class Data {
        public List<TrendItem> trends;
    }
}