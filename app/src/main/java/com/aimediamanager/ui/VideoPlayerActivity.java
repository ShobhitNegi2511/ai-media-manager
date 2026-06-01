package com.aimediamanager.ui;

import android.net.Uri;
import android.os.Bundle;
import android.util.Log;
import android.view.View;
import android.view.WindowManager;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;

import androidx.annotation.NonNull;
import androidx.appcompat.app.AppCompatActivity;
import androidx.media3.common.MediaItem;
import androidx.media3.common.PlaybackException;
import androidx.media3.common.Player;
import androidx.media3.datasource.okhttp.OkHttpDataSource;
import androidx.media3.exoplayer.ExoPlayer;
import androidx.media3.exoplayer.source.DefaultMediaSourceFactory;
import androidx.media3.ui.PlayerView;

import com.aimediamanager.R;
import com.google.android.material.button.MaterialButton;

import okhttp3.OkHttpClient;

import java.util.concurrent.TimeUnit;

/**
 * Full-screen video player using ExoPlayer (Media3).
 *
 * Uses OkHttp as the data source for better HTTP connection handling
 * (keep-alive, Range requests, timeouts) — critical for LAN streaming
 * from a Flask backend.
 *
 * Launch with:
 *   Intent i = new Intent(ctx, VideoPlayerActivity.class);
 *   i.putExtra("VIDEO_URL", "http://192.168.x.x:5000/video/<job_id>.mp4");
 *   startActivity(i);
 */
public class VideoPlayerActivity extends AppCompatActivity {

    private static final String TAG = "VideoPlayer";

    private ExoPlayer    player;
    private PlayerView   playerView;
    private LinearLayout loadingOverlay;
    private LinearLayout errorOverlay;
    private TextView     tvError;
    private String       videoUrl;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        // Fullscreen immersive
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        getWindow().getDecorView().setSystemUiVisibility(
                View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
                        | View.SYSTEM_UI_FLAG_FULLSCREEN
                        | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                        | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                        | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
                        | View.SYSTEM_UI_FLAG_LAYOUT_STABLE);

        setContentView(R.layout.activity_video_player);

        // Bind views
        playerView     = findViewById(R.id.player_view);
        loadingOverlay = findViewById(R.id.loadingOverlay);
        errorOverlay   = findViewById(R.id.errorOverlay);
        tvError        = findViewById(R.id.tvError);

        ImageView btnBack = findViewById(R.id.btnBack);
        btnBack.setOnClickListener(v -> finish());

        MaterialButton btnRetry = findViewById(R.id.btnRetry);
        btnRetry.setOnClickListener(v -> {
            errorOverlay.setVisibility(View.GONE);
            loadingOverlay.setVisibility(View.VISIBLE);
            initializePlayer(videoUrl);
        });

        // Get video URL
        videoUrl = getIntent().getStringExtra("VIDEO_URL");
        if (videoUrl == null || videoUrl.isEmpty()) {
            tvError.setText("No video URL provided");
            loadingOverlay.setVisibility(View.GONE);
            errorOverlay.setVisibility(View.VISIBLE);
            return;
        }

        Log.d(TAG, "Playing video: " + videoUrl);
        initializePlayer(videoUrl);
    }

    private void initializePlayer(String url) {
        // Release previous player if retrying
        if (player != null) {
            player.release();
            player = null;
        }

        // OkHttp client with generous timeouts for LAN streaming
        OkHttpClient httpClient = new OkHttpClient.Builder()
                .connectTimeout(15, TimeUnit.SECONDS)
                .readTimeout(30, TimeUnit.SECONDS)
                .writeTimeout(15, TimeUnit.SECONDS)
                .build();

        // OkHttp as data source — better than default HttpURLConnection
        // for handling Range requests and keep-alive connections
        OkHttpDataSource.Factory dataSourceFactory =
                new OkHttpDataSource.Factory(httpClient)
                        .setUserAgent("AIMediaManager-Android/2.0");

        // Build ExoPlayer with OkHttp data source
        player = new ExoPlayer.Builder(this)
                .setMediaSourceFactory(
                        new DefaultMediaSourceFactory(this)
                                .setDataSourceFactory(dataSourceFactory)
                )
                .build();

        playerView.setPlayer(player);

        // Listen for state changes
        player.addListener(new Player.Listener() {
            @Override
            public void onPlaybackStateChanged(int playbackState) {
                switch (playbackState) {
                    case Player.STATE_READY:
                        // Video loaded — hide loading overlay
                        loadingOverlay.setVisibility(View.GONE);
                        errorOverlay.setVisibility(View.GONE);
                        Log.d(TAG, "Video ready. Duration: " + player.getDuration() + "ms");
                        break;

                    case Player.STATE_BUFFERING:
                        Log.d(TAG, "Buffering…");
                        break;

                    case Player.STATE_ENDED:
                        Log.d(TAG, "Video playback ended");
                        break;

                    case Player.STATE_IDLE:
                        break;
                }
            }

            @Override
            public void onPlayerError(@NonNull PlaybackException error) {
                Log.e(TAG, "Playback error: " + error.getMessage(), error);

                String message;
                if (error.errorCode == PlaybackException.ERROR_CODE_IO_NETWORK_CONNECTION_FAILED) {
                    message = "Cannot connect to server.\nCheck that the server is running.";
                } else if (error.errorCode == PlaybackException.ERROR_CODE_IO_NETWORK_CONNECTION_TIMEOUT) {
                    message = "Connection timed out.\nCheck your WiFi connection.";
                } else if (error.errorCode == PlaybackException.ERROR_CODE_IO_BAD_HTTP_STATUS) {
                    message = "Video not found on server (HTTP error).";
                } else {
                    message = "Playback error: " + error.getMessage();
                }

                loadingOverlay.setVisibility(View.GONE);
                errorOverlay.setVisibility(View.VISIBLE);
                tvError.setText(message);
            }
        });

        // Set media and start playback
        MediaItem mediaItem = MediaItem.fromUri(Uri.parse(url));
        player.setMediaItem(mediaItem);
        player.setPlayWhenReady(true);
        player.prepare();
    }

    @Override
    protected void onPause() {
        super.onPause();
        if (player != null) {
            player.pause();
        }
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (player != null) {
            player.play();
        }
    }

    @Override
    protected void onDestroy() {
        super.onDestroy();
        if (player != null) {
            player.release();
            player = null;
        }
    }
}
