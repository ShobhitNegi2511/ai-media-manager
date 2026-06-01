package com.aimediamanager.network;

import com.aimediamanager.models.BaseResponse;
import com.aimediamanager.models.CameraTips;
import com.aimediamanager.models.GenerateRequest;
import com.aimediamanager.models.GeneratedHistoryResponse;
import com.aimediamanager.models.HistoryResponse;
import com.aimediamanager.models.IdeasResponse;
import com.aimediamanager.models.ScriptResponse;
import com.aimediamanager.models.TrendsResponse;
import com.aimediamanager.models.VideoJobResponse;
import com.aimediamanager.models.VideoRequest;
import com.aimediamanager.models.VideoStatusResponse;
import com.aimediamanager.models.HealthResponse;

import retrofit2.Call;
import retrofit2.http.Body;
import retrofit2.http.DELETE;
import retrofit2.http.GET;
import retrofit2.http.POST;
import retrofit2.http.Path;
import retrofit2.http.Query;

public interface ApiService {

    // ── Health ────────────────────────────────────────────────────────────────
    @GET("health")
    Call<HealthResponse> health();

    // ── Trends ───────────────────────────────────────────────────────────────
    @GET("trends")
    Call<TrendsResponse> getTrends(
            @Query("limit")  int limit,
            @Query("source") String source
    );

    // ── Ideas ─────────────────────────────────────────────────────────────────
    @GET("ideas")
    Call<IdeasResponse> getIdeas(
            @Query("topic") String topic,
            @Query("limit") int limit
    );

    // ── Generate content (used by ResultActivity)
    @POST("generate")
    Call<ScriptResponse> generateContent(@Body GenerateRequest body);

    // ── Generate script (used by ScriptActivity)
    @POST("generate-script")
    Call<ScriptResponse> generateScript(@Body GenerateRequest body);

    // ── Video generation ──────────────────────────────────────────────────────
    @POST("generate-video")
    Call<VideoJobResponse> generateVideo(@Body VideoRequest body);

    @GET("video-status/{jobId}")
    Call<VideoStatusResponse> videoStatus(@Path("jobId") String jobId);

    // ── Camera tips ───────────────────────────────────────────────────────────
    @GET("camera-tips")
    Call<CameraTips> getCameraTips(
            @Query("topic")    String topic,
            @Query("platform") String platform
    );

    // ── History ───────────────────────────────────────────────────────────────
    @GET("history/searches")
    Call<HistoryResponse> getSearchHistory(@Query("limit") int limit);

    @GET("history/generated")
    Call<GeneratedHistoryResponse> getGeneratedHistory(
            @Query("topic") String topic,
            @Query("limit") int limit
    );

    @DELETE("history/clear")
    Call<BaseResponse> clearCache();
}
