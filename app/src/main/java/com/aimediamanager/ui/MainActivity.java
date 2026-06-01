package com.aimediamanager.ui;

import android.content.Intent;
import android.os.Bundle;
import android.text.TextUtils;
import android.view.View;
import android.widget.*;

import androidx.appcompat.app.AppCompatActivity;

import com.aimediamanager.R;
import com.aimediamanager.models.HealthResponse;
import com.aimediamanager.network.ApiClient;
import com.aimediamanager.utils.Prefs;
import com.aimediamanager.utils.UiUtils;

import retrofit2.Call;
import retrofit2.Callback;
import retrofit2.Response;

public class MainActivity extends AppCompatActivity {

    private EditText etTopic;
    private com.google.android.material.button.MaterialButton btnSearch, btnTrending, btnHistory;
    private TextView tvServerStatus;
    private View progressBar;
    private Prefs prefs;

    private static final String[] QUICK_TOPICS = {
            "AI & Technology", "Fitness", "Finance", "Food", "Travel",
            "Gaming", "Fashion", "Business", "Education", "Entertainment"
    };

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_main);

        prefs = new Prefs(this);
        ApiClient.initIfNeeded(this);

        bindViews();
        setupQuickChips();
        pingServer();
        loadLastTopic();
    }

    private void bindViews() {
        etTopic = findViewById(R.id.etTopic);
        btnSearch = findViewById(R.id.btnSearch);
        btnTrending = findViewById(R.id.btnTrending);
        btnHistory = findViewById(R.id.btnHistory);
        tvServerStatus = findViewById(R.id.tvServerStatus);
        progressBar = findViewById(R.id.progressBar);

        // Settings icon (repurposed toolbar id)
        View settingsIcon = findViewById(R.id.toolbar);
        if (settingsIcon != null) {
            settingsIcon.setOnClickListener(v ->
                startActivity(new Intent(this, SettingsActivity.class)));
        }

        btnSearch.setOnClickListener(v -> openIdeas());
        btnTrending.setOnClickListener(v -> openTrending());
        btnHistory.setOnClickListener(v -> openHistory());

        etTopic.setOnEditorActionListener((v, actionId, event) -> {
            openIdeas();
            return true;
        });
    }

    private void setupQuickChips() {
        LinearLayout chipContainer = findViewById(R.id.chipContainer);

        for (String topic : QUICK_TOPICS) {
            com.google.android.material.chip.Chip chip =
                    new com.google.android.material.chip.Chip(this);
            chip.setText(topic);
            chip.setCheckable(false);
            chip.setChipBackgroundColorResource(R.color.surfaceVariant);
            chip.setTextColor(getResources().getColor(R.color.textSecondary, getTheme()));
            chip.setChipStrokeColorResource(R.color.divider);
            chip.setChipStrokeWidth(1f);
            chip.setOnClickListener(v -> {
                etTopic.setText(topic);
                openIdeas();
            });
            chipContainer.addView(chip);
        }
    }

    private void openIdeas() {
        String topic = etTopic.getText().toString().trim();
        if (TextUtils.isEmpty(topic)) {
            UiUtils.showToast(this, "Please enter a topic first");
            etTopic.requestFocus();
            return;
        }
        prefs.setLastTopic(topic);
        Intent intent = new Intent(this, IdeasActivity.class);
        intent.putExtra("topic", topic);
        startActivity(intent);
    }

    private void openTrending() {
        startActivity(new Intent(this, TrendingActivity.class));
    }

    private void openHistory() {
        startActivity(new Intent(this, HistoryActivity.class));
    }

    private void loadLastTopic() {
        String last = prefs.getLastTopic();
        if (!TextUtils.isEmpty(last)) {
            etTopic.setText(last);
        }
    }

    private void pingServer() {
        tvServerStatus.setText("🟡 Connecting…");
        UiUtils.setVisible(progressBar, true);

        ApiClient.getInstance().api().health().enqueue(new Callback<HealthResponse>() {
            @Override
            public void onResponse(Call<HealthResponse> call, Response<HealthResponse> response) {
                runOnUiThread(() -> {
                    UiUtils.setVisible(progressBar, false);
                    if (response.isSuccessful() && response.body() != null && response.body().isOk()) {
                        tvServerStatus.setText("🟢 Connected — " + prefs.getServerIp() + ":" + prefs.getServerPort());
                    } else {
                        tvServerStatus.setText("🔴 Server error");
                    }
                });
            }

            @Override
            public void onFailure(Call<HealthResponse> call, Throwable t) {
                runOnUiThread(() -> {
                    UiUtils.setVisible(progressBar, false);
                    tvServerStatus.setText("🔴 Unreachable — check Settings");
                });
            }
        });
    }

    @Override
    protected void onResume() {
        super.onResume();
        ApiClient.initIfNeeded(this);
        pingServer();
    }
}
