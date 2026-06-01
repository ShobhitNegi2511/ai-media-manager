package com.aimediamanager.ui;

import android.content.Intent;
import android.os.Bundle;
import android.view.*;
import android.widget.*;
import androidx.appcompat.app.AppCompatActivity;
import com.aimediamanager.R;
import com.aimediamanager.models.*;
import com.aimediamanager.network.ApiClient;
import com.aimediamanager.utils.UiUtils;
import com.google.android.material.chip.Chip;
import com.google.android.material.chip.ChipGroup;
import retrofit2.Call;
import retrofit2.Callback;
import retrofit2.Response;

public class ScriptActivity extends AppCompatActivity {

    private ProgressBar progressBar;
    private ScrollView  scrollContent;
    private TextView    tvHook, tvScript, tvCta, tvFormat, tvDuration;
    private ChipGroup   chipHashtags;
    private LinearLayout layoutTaglines, layoutOutline;
    private Button      btnCopyAll, btnGenerateVideo;

    private String topic, idea;
    private ScriptData currentContent;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_script);
        setSupportActionBar(findViewById(R.id.toolbar));
        if (getSupportActionBar() != null) {
            getSupportActionBar().setDisplayHomeAsUpEnabled(true);
            getSupportActionBar().setTitle("✍️ Content Package");
        }

        topic = getIntent().getStringExtra("topic");
        idea  = getIntent().getStringExtra("idea");

        bindViews();
        generateScript();
    }

    private void bindViews() {
        progressBar   = findViewById(R.id.progressBar);
        scrollContent = findViewById(R.id.scrollContent);
        tvHook        = findViewById(R.id.tvHook);
        tvScript      = findViewById(R.id.tvScript);
        tvCta         = findViewById(R.id.tvCta);
        tvFormat      = findViewById(R.id.tvFormat);
        tvDuration    = findViewById(R.id.tvDuration);
        chipHashtags  = findViewById(R.id.chipHashtags);
        layoutTaglines= findViewById(R.id.layoutTaglines);
        layoutOutline = findViewById(R.id.layoutOutline);
        btnCopyAll    = findViewById(R.id.btnCopyAll);
        btnGenerateVideo = findViewById(R.id.btnGenerateVideo);

        btnCopyAll.setOnClickListener(v -> copyAll());
        btnGenerateVideo.setOnClickListener(v -> openVideoScreen());

        // Individual copy buttons
        findViewById(R.id.btnCopyHook).setOnClickListener(v ->
            UiUtils.copyToClipboard(this, "hook", tvHook.getText().toString()));
        findViewById(R.id.btnCopyScript).setOnClickListener(v ->
            UiUtils.copyToClipboard(this, "script", tvScript.getText().toString()));
        findViewById(R.id.btnCopyHashtags).setOnClickListener(v ->
            copyHashtags());
    }

    private void generateScript() {
        UiUtils.setVisible(progressBar, true);
        UiUtils.setVisible(scrollContent, false);

        GenerateRequest req = new GenerateRequest(topic, idea);
        ApiClient.getInstance().api().generateScript(req)
                .enqueue(new Callback<ScriptResponse>() {
            @Override public void onResponse(Call<ScriptResponse> call,
                                              Response<ScriptResponse> response) {
                runOnUiThread(() -> {
                    UiUtils.setVisible(progressBar, false);
                    if (response.isSuccessful() && response.body() != null
                            && response.body().success) {
                        currentContent = response.body().data;
                        populateUi(currentContent);
                        UiUtils.setVisible(scrollContent, true);
                    } else {
                        UiUtils.showSnackbar(progressBar, "Failed to generate content");
                    }
                });
            }
            @Override public void onFailure(Call<ScriptResponse> call, Throwable t) {
                runOnUiThread(() -> {
                    UiUtils.setVisible(progressBar, false);
                    UiUtils.showSnackbar(progressBar,
                        "Network error: " + t.getMessage());
                });
            }
        });
    }

    private void populateUi(ScriptData d) {
        tvHook.setText(d.hook);
        tvScript.setText(d.script);
        tvCta.setText(d.cta);
        tvFormat.setText("📱 " + d.format);
        tvDuration.setText("⏱ " + d.duration);

        // Hashtags
        chipHashtags.removeAllViews();
        if (d.hashtags != null) {
            for (String tag : d.hashtags) {
                Chip c = new Chip(this);
                c.setText(tag);
                c.setCheckable(false);
                c.setOnClickListener(v -> UiUtils.copyToClipboard(this, "tag", tag));
                chipHashtags.addView(c);
            }
        }

        // Taglines
        layoutTaglines.removeAllViews();
        if (d.taglines != null) {
            for (String tl : d.taglines) {
                TextView tv = makeBodyText("• " + tl);
                layoutTaglines.addView(tv);
            }
        }

        // Outline
        layoutOutline.removeAllViews();
        if (d.outline != null) {
            for (OutlineItem seg : d.outline) {
                TextView tv = makeBodyText("  [" + seg.second + "s]  " + seg.action);
                layoutOutline.addView(tv);
            }
        }
    }

    private TextView makeBodyText(String text) {
        TextView tv = new TextView(this);
        tv.setText(text);
        tv.setTextSize(14f);
        tv.setPadding(0, 8, 0, 8);
        return tv;
    }

    private void copyAll() {
        if (currentContent == null) return;
        StringBuilder sb = new StringBuilder();
        sb.append("🎣 HOOK:\n").append(currentContent.hook).append("\n\n");
        sb.append("📜 SCRIPT:\n").append(currentContent.script).append("\n\n");
        sb.append("📣 CTA:\n").append(currentContent.cta).append("\n\n");
        sb.append("🏷️ HASHTAGS:\n").append(String.join(" ", currentContent.hashtags));
        UiUtils.copyToClipboard(this, "content", sb.toString());
    }

    private void copyHashtags() {
        if (currentContent == null || currentContent.hashtags == null) return;
        UiUtils.copyToClipboard(this, "hashtags",
            String.join(" ", currentContent.hashtags));
    }

    private void openVideoScreen() {
        if (currentContent == null) return;
        Intent intent = new Intent(this, VideoActivity.class);
        intent.putExtra("topic",  currentContent.topic);
        intent.putExtra("idea",   currentContent.idea);
        intent.putExtra("script", currentContent.script);
        startActivity(intent);
    }

    @Override public boolean onSupportNavigateUp() { finish(); return true; }
}
