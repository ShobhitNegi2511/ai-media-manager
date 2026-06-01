package com.aimediamanager.ui;

import com.aimediamanager.R;

import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.Intent;
import android.os.Bundle;
import android.view.View;
import android.widget.*;

import androidx.appcompat.app.AppCompatActivity;
import androidx.core.widget.NestedScrollView;

import com.aimediamanager.network.ApiClient;
import com.aimediamanager.models.*;

import com.google.android.material.chip.Chip;
import com.google.android.material.chip.ChipGroup;

import java.util.List;

import retrofit2.Call;
import retrofit2.Callback;
import retrofit2.Response;

public class ResultActivity extends AppCompatActivity {

    private NestedScrollView contentLayout;
    private ProgressBar progressBar;
    private TextView errorText;
    private ImageView backButton;
    private Button copyAllButton;
    private Button cameraButton;
    private Button videoButton;

    private TextView topicTextView, ideaTextView;
    private ChipGroup broadChipGroup, midChipGroup, nicheChipGroup;
    private TextView captionTipText;
    private LinearLayout taglinesContainer;
    private TextView formatText, lengthText, openingHookText;
    private LinearLayout outlineContainer, anglesContainer, ctaContainer;

    private String topic, idea;

    private ScriptResponse cachedData;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_result);

        topic = getIntent().getStringExtra("topic");
        idea  = getIntent().getStringExtra("idea");

        initViews();

        ApiClient.initIfNeeded(this);
        loadContent();
    }

    private void initViews() {
        contentLayout = findViewById(R.id.contentLayout);
        progressBar = findViewById(R.id.progressBar);
        errorText = findViewById(R.id.errorText);
        backButton = findViewById(R.id.backButton);
        copyAllButton = findViewById(R.id.copyAllButton);

        topicTextView = findViewById(R.id.topicTextView);
        ideaTextView = findViewById(R.id.ideaTextView);
        broadChipGroup = findViewById(R.id.broadChipGroup);
        midChipGroup = findViewById(R.id.midChipGroup);
        nicheChipGroup = findViewById(R.id.nicheChipGroup);
        captionTipText = findViewById(R.id.captionTipText);
        taglinesContainer = findViewById(R.id.taglinesContainer);
        formatText = findViewById(R.id.formatText);
        lengthText = findViewById(R.id.lengthText);
        openingHookText = findViewById(R.id.openingHookText);
        outlineContainer = findViewById(R.id.outlineContainer);
        anglesContainer = findViewById(R.id.anglesContainer);
        ctaContainer = findViewById(R.id.ctaContainer);

        topicTextView.setText(topic);
        ideaTextView.setText(idea);

        backButton.setOnClickListener(v -> finish());
        copyAllButton.setOnClickListener(v -> copyAllToClipboard());

        cameraButton = findViewById(R.id.cameraButton);
        videoButton = findViewById(R.id.videoButton);

        cameraButton.setOnClickListener(v -> {
            Intent i = new Intent(this, CameraActivity.class);
            i.putExtra("topic", topic);
            i.putExtra("platform", "reels");
            startActivity(i);
        });

        videoButton.setOnClickListener(v -> {
            Intent i = new Intent(this, VideoActivity.class);
            i.putExtra("topic", topic);
            i.putExtra("idea", idea);
            startActivity(i);
        });
    }

    private void loadContent() {
        contentLayout.setVisibility(View.GONE);
        progressBar.setVisibility(View.VISIBLE);

        ApiClient.getInstance().api()
                .generateContent(new GenerateRequest(topic, idea))
                .enqueue(new Callback<ScriptResponse>() {

                    @Override
                    public void onResponse(Call<ScriptResponse> call, Response<ScriptResponse> response) {
                        progressBar.setVisibility(View.GONE);

                        if (response.isSuccessful() && response.body() != null) {
                            cachedData = response.body();
                            displayContent(cachedData.data);
                            contentLayout.setVisibility(View.VISIBLE);
                        } else {
                            showError("Failed to generate content");
                        }
                    }

                    @Override
                    public void onFailure(Call<ScriptResponse> call, Throwable t) {
                        progressBar.setVisibility(View.GONE);
                        showError("Network error: " + t.getMessage());
                    }
                });
    }

    private void displayContent(ScriptData data) {

        if (data.hashtags != null) {
            addChips(broadChipGroup, data.hashtags);
        }

        if (data.taglines != null) {
            for (String tagline : data.taglines) {
                TextView tv = new TextView(this);
                tv.setText("• " + tagline);
                taglinesContainer.addView(tv);
            }
        }

        formatText.setText(data.format);
        lengthText.setText(data.duration);
        openingHookText.setText(data.hook);

        if (data.outline != null) {
            for (OutlineItem item : data.outline) {
                TextView tv = new TextView(this);
                tv.setText(item.second + " - " + item.action);
                outlineContainer.addView(tv);
            }
        }

        if (data.taglines != null) {
            for (String angle : data.taglines) {
                TextView tv = new TextView(this);
                tv.setText("• " + angle);
                anglesContainer.addView(tv);
            }
        }

        if (data.cta != null) {
            TextView tv = new TextView(this);
            tv.setText(data.cta);
            ctaContainer.addView(tv);
        }
    }

    private void addChips(ChipGroup group, List<String> tags) {
        group.removeAllViews();
        for (String tag : tags) {
            Chip chip = new Chip(this);
            chip.setText(tag);
            group.addView(chip);
        }
    }

    private void copyAllToClipboard() {
        if (cachedData == null) return;

        ScriptData data = cachedData.data;

        String text = "Topic: " + topic + "\nIdea: " + idea + "\nHook: " + data.hook;

        ClipboardManager cm = (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
        cm.setPrimaryClip(ClipData.newPlainText("AI Content", text));

        Toast.makeText(this, "Copied!", Toast.LENGTH_SHORT).show();
    }

    private void showError(String message) {
        errorText.setVisibility(View.VISIBLE);
        errorText.setText(message);
    }
}