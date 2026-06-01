package com.aimediamanager.ui;

import android.os.Bundle;
import android.view.LayoutInflater;
import android.view.View;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.TextView;
import android.widget.Toast;

import androidx.appcompat.app.AppCompatActivity;

import com.aimediamanager.R;
import com.aimediamanager.models.CameraTips;
import com.aimediamanager.network.ApiClient;

import java.util.List;


public class CameraActivity extends AppCompatActivity {

    private ProgressBar progressBar;

    private TextView errorText;
    private ImageView backButton;


    // Tip containers
    private LinearLayout posesContainer;
    private LinearLayout lightingContainer;
    private LinearLayout actionsContainer;
    private LinearLayout hooksContainer;


    private String topic, platform;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_camera);

        topic    = getIntent().getStringExtra("topic");
        platform = getIntent().getStringExtra("platform");
        if (topic == null)    topic    = "general";
        if (platform == null) platform = "reels";

        initViews();
        ApiClient.initIfNeeded(this);
        loadTips();
    }

    private void initViews() {
        progressBar     = findViewById(R.id.progressBar);

        errorText       = findViewById(R.id.errorText);
        backButton      = findViewById(R.id.backButton);


        posesContainer    = findViewById(R.id.posesContainer);
        lightingContainer = findViewById(R.id.lightingContainer);
        actionsContainer  = findViewById(R.id.actionsContainer);
        hooksContainer    = findViewById(R.id.hooksContainer);




        backButton.setOnClickListener(v -> finish());
    }

    private void loadTips() {

        progressBar.setVisibility(View.VISIBLE);

        ApiClient.getInstance().api()
                .getCameraTips(topic, platform)
                .enqueue(new retrofit2.Callback<CameraTips>() {

                    @Override
                    public void onResponse(retrofit2.Call<CameraTips> call,
                                           retrofit2.Response<CameraTips> response) {

                        progressBar.setVisibility(View.GONE);

                        if (response.isSuccessful() && response.body() != null) {

                            CameraTips tips = response.body();

                            displayTips(tips);

                        } else {
                            errorText.setVisibility(View.VISIBLE);
                            errorText.setText("Failed to load tips");
                        }
                    }

                    @Override
                    public void onFailure(retrofit2.Call<CameraTips> call, Throwable t) {

                        progressBar.setVisibility(View.GONE);

                        errorText.setVisibility(View.VISIBLE);
                        errorText.setText("Error: " + t.getMessage());
                    }
                });
    }

    private void displayTips(CameraTips tips) {
        addTipRows(posesContainer,    tips.poses,    "🧍");
        addTipRows(lightingContainer, tips.lighting, "💡");
        addTipRows(actionsContainer,  tips.actions,  "🎬");
        addTipRows(hooksContainer,    tips.hooks,    "⚡");



    }

    private void addTipRows(LinearLayout container, List<String> tips, String emoji) {
        container.removeAllViews();
        if (tips == null) return;
        for (int i = 0; i < tips.size(); i++) {
            View row = LayoutInflater.from(this)
                    .inflate(R.layout.item_tip_row, container, false);
            TextView numberText = row.findViewById(R.id.tipNumberText);
            TextView bodyText   = row.findViewById(R.id.tipBodyText);
            numberText.setText(emoji + " " + (i + 1));
            bodyText.setText(tips.get(i));
            container.addView(row);
        }
    }

    private void showError(String msg) {
        errorText.setVisibility(View.VISIBLE);
        errorText.setText(msg);
        Toast.makeText(this, msg, Toast.LENGTH_SHORT).show();
    }
}
