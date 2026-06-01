package com.aimediamanager.ui;

import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.widget.*;
import androidx.appcompat.app.AppCompatActivity;
import com.aimediamanager.R;
import com.aimediamanager.models.*;
import com.aimediamanager.network.ApiClient;
import com.aimediamanager.utils.Prefs;
import com.aimediamanager.utils.UiUtils;
import com.google.android.material.button.MaterialButton;
import retrofit2.Call;
import retrofit2.Callback;
import retrofit2.Response;
import java.util.ArrayList;

public class VideoActivity extends AppCompatActivity {

    private ProgressBar    progressBar;
    private TextView       tvStatus, tvPercent;
    private MaterialButton btnWatch, btnDownload, btnCancel;

    private String      jobId;
    private final Handler pollHandler = new Handler(Looper.getMainLooper());
    private boolean     polling = false;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_video);
        setSupportActionBar(findViewById(R.id.toolbar));
        if (getSupportActionBar() != null) {
            getSupportActionBar().setDisplayHomeAsUpEnabled(true);
            getSupportActionBar().setTitle("🎬 Video Generation");
        }

        progressBar = findViewById(R.id.progressBar);
        tvStatus    = findViewById(R.id.tvStatus);
        tvPercent   = findViewById(R.id.tvPercent);
        btnWatch    = findViewById(R.id.btnWatch);
        btnDownload = findViewById(R.id.btnDownload);
        btnCancel   = findViewById(R.id.btnCancel);

        btnCancel.setOnClickListener(v -> finish());

        String topic  = getIntent().getStringExtra("topic");
        String idea   = getIntent().getStringExtra("idea");
        String script = getIntent().getStringExtra("script");

        startVideoJob(topic, idea, script);
    }

    private void startVideoJob(String topic, String idea, String script) {
        tvStatus.setText("⏳ Queuing video job…");

        VideoRequest req = new VideoRequest();
        req.topic   = topic;
        req.idea    = idea;
        req.script  = script;
        req.outline = new ArrayList<>();

        ApiClient.getInstance().api().generateVideo(req)
                .enqueue(new Callback<VideoJobResponse>() {
                    @Override public void onResponse(Call<VideoJobResponse> call,
                                                     Response<VideoJobResponse> response) {
                        runOnUiThread(() -> {
                            if (response.isSuccessful() && response.body() != null
                                    && response.body().success) {
                                jobId = response.body().data.get("job_id");
                                tvStatus.setText("✅ Job started — generating video…");
                                startPolling();
                            } else {
                                tvStatus.setText("❌ Failed to start job");
                            }
                        });
                    }
                    @Override public void onFailure(Call<VideoJobResponse> call, Throwable t) {
                        runOnUiThread(() ->
                                tvStatus.setText("❌ Network error: " + t.getMessage()));
                    }
                });
    }

    private void startPolling() {
        polling = true;

        final Runnable[] poll = new Runnable[1];
        poll[0] = () -> {
            if (!polling || jobId == null) return;

            ApiClient.getInstance().api().videoStatus(jobId)
                    .enqueue(new Callback<VideoStatusResponse>() {
                        @Override public void onResponse(Call<VideoStatusResponse> call,
                                                         Response<VideoStatusResponse> r) {
                            if (r.isSuccessful() && r.body() != null && r.body().data != null) {
                                VideoStatusResponse.VideoStatusData d = r.body().data;
                                runOnUiThread(() -> updateStatus(d));

                                // Keep polling until done or error
                                if (!d.status.equals("done") && !d.status.equals("error")) {
                                    pollHandler.postDelayed(poll[0], 3000);
                                }
                            } else {
                                // Retry on bad response
                                pollHandler.postDelayed(poll[0], 3000);
                            }
                        }
                        @Override public void onFailure(Call<VideoStatusResponse> c, Throwable t) {
                            pollHandler.postDelayed(poll[0], 5000);
                        }
                    });
        };

        pollHandler.post(poll[0]);
    }

    private void updateStatus(VideoStatusResponse.VideoStatusData d) {
        progressBar.setProgress(d.progress);
        tvPercent.setText(d.progress + "%");
        switch (d.status) {
            case "queued":            tvStatus.setText("⏳ Queued…"); break;
            case "generating_frames": tvStatus.setText("🖼️ Rendering frames…"); break;
            case "building_video":    tvStatus.setText("🎞️ Stitching video…"); break;
            case "done":
                progressBar.setProgress(100);
                tvPercent.setText("100%");
                tvStatus.setText("🎉 Video ready!");

                // Show action buttons
                btnWatch.setVisibility(android.view.View.VISIBLE);
                btnDownload.setVisibility(android.view.View.VISIBLE);

                // Primary: Watch in ExoPlayer (in-app)
                btnWatch.setOnClickListener(v -> openInExoPlayer());

                // Secondary: Open in external player
                btnDownload.setOnClickListener(v -> openInExternalPlayer());

                polling = false;
                break;
            case "error":
                tvStatus.setText("❌ Error: " + d.error);
                polling = false;
                break;
        }
    }

    /**
     * Open video in the built-in ExoPlayer-based VideoPlayerActivity.
     * This is the RECOMMENDED approach — handles Range requests, buffering,
     * and keep-alive connections via OkHttp.
     */
    private void openInExoPlayer() {
        String videoUrl = buildVideoStreamUrl();

        Intent intent = new Intent(this, VideoPlayerActivity.class);
        intent.putExtra("VIDEO_URL", videoUrl);
        startActivity(intent);
    }

    /**
     * Fallback: Open video in the device's default video player via Intent.
     * Works if the user prefers their own player (VLC, MX Player, etc).
     */
    private void openInExternalPlayer() {
        String videoUrl = buildVideoStreamUrl();

        Intent intent = new Intent(Intent.ACTION_VIEW);
        intent.setDataAndType(Uri.parse(videoUrl), "video/mp4");
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        try {
            startActivity(intent);
        } catch (Exception e) {
            // Fallback: copy URL to clipboard
            android.content.ClipboardManager cm =
                    (android.content.ClipboardManager) getSystemService(CLIPBOARD_SERVICE);
            cm.setPrimaryClip(android.content.ClipData.newPlainText("video_url", videoUrl));
            UiUtils.showToast(this, "URL copied! Paste in browser: " + videoUrl);
        }
    }

    /**
     * Build the streaming video URL using the /video/<job_id>.mp4 endpoint.
     * This endpoint supports Range requests and proper Content-Length headers.
     */
    private String buildVideoStreamUrl() {
        Prefs prefs = new Prefs(this);
        return "http://" + prefs.getServerIp() + ":"
                + prefs.getServerPort() + "/video/" + jobId + ".mp4";
    }

    @Override protected void onDestroy() {
        polling = false;
        pollHandler.removeCallbacksAndMessages(null);
        super.onDestroy();
    }

    @Override public boolean onSupportNavigateUp() { finish(); return true; }
}