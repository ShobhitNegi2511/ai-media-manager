package com.aimediamanager.ui;

import retrofit2.Call;
import retrofit2.Callback;
import retrofit2.Response;
import android.os.Bundle;
import android.text.TextUtils;
import com.aimediamanager.models.HealthResponse;
import android.widget.*;
import androidx.appcompat.app.AppCompatActivity;
import androidx.appcompat.app.AppCompatDelegate;
import com.aimediamanager.R;
import com.aimediamanager.network.ApiClient;
import com.aimediamanager.utils.Prefs;
import com.aimediamanager.utils.UiUtils;

public class SettingsActivity extends AppCompatActivity {

    private EditText  etIp, etPort;
    private Switch    switchDark;
    private Button    btnSave, btnPing, btnClearCache;
    private TextView  tvPingResult;
    private Prefs     prefs;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_settings);
        setSupportActionBar(findViewById(R.id.toolbar));
        if (getSupportActionBar() != null) {
            getSupportActionBar().setDisplayHomeAsUpEnabled(true);
            getSupportActionBar().setTitle("⚙️ Settings");
        }

        prefs = new Prefs(this);

        etIp         = findViewById(R.id.etIp);
        etPort       = findViewById(R.id.etPort);
        switchDark   = findViewById(R.id.switchDark);
        btnSave      = findViewById(R.id.btnSave);
        btnPing      = findViewById(R.id.btnPing);
        btnClearCache= findViewById(R.id.btnClearCache);
        tvPingResult = findViewById(R.id.tvPingResult);

        // Load current values
        etIp.setText(prefs.getServerIp());
        etPort.setText(String.valueOf(prefs.getServerPort()));
        switchDark.setChecked(prefs.isDarkMode());

        btnSave.setOnClickListener(v -> saveSettings());
        btnPing.setOnClickListener(v -> pingServer());
        btnClearCache.setOnClickListener(v -> clearCache());

        switchDark.setOnCheckedChangeListener((btn, checked) -> {
            prefs.setDarkMode(checked);
            AppCompatDelegate.setDefaultNightMode(
                checked ? AppCompatDelegate.MODE_NIGHT_YES
                        : AppCompatDelegate.MODE_NIGHT_NO);
        });
    }

    private void saveSettings() {
        String ip   = etIp.getText().toString().trim();
        String port = etPort.getText().toString().trim();
        if (TextUtils.isEmpty(ip)) { UiUtils.showToast(this, "IP cannot be empty"); return; }
        int portNum;
        try { portNum = Integer.parseInt(port); }
        catch (NumberFormatException e) { UiUtils.showToast(this, "Invalid port"); return; }
        prefs.setServerIp(ip);
        prefs.setServerPort(portNum);
        ApiClient.init(ip, portNum);
        UiUtils.showToast(this, "✅ Settings saved");
        pingServer();
    }


    private void pingServer() {
        tvPingResult.setText("🟡 Pinging...");

        ApiClient.getInstance().api().health().enqueue(new Callback<HealthResponse>() {

            @Override
            public void onResponse(Call<HealthResponse> call,
                                   Response<HealthResponse> response) {

                runOnUiThread(() -> {
                    if (response.isSuccessful() &&
                            response.body() != null &&
                            response.body().isOk()) {

                        tvPingResult.setText("🟢 Server reachable");
                    } else {
                        tvPingResult.setText("🔴 Server returned error");
                    }
                });
            }

            @Override
            public void onFailure(Call<HealthResponse> call, Throwable t) {
                runOnUiThread(() -> {
                    tvPingResult.setText("🔴 Failed to connect");
                });
            }
        });
    }



    private void clearCache() {
        ApiClient.getInstance().api().clearCache().enqueue(
            new retrofit2.Callback<com.aimediamanager.models.BaseResponse>() {
                @Override public void onResponse(retrofit2.Call<com.aimediamanager.models.BaseResponse> call,
                                                  retrofit2.Response<com.aimediamanager.models.BaseResponse> r) {
                    runOnUiThread(() -> UiUtils.showToast(SettingsActivity.this,
                        r.isSuccessful() ? "✅ Cache cleared" : "❌ Clear failed"));
                }
                @Override public void onFailure(retrofit2.Call<com.aimediamanager.models.BaseResponse> call, Throwable t) {
                    runOnUiThread(() -> UiUtils.showToast(SettingsActivity.this, "❌ " + t.getMessage()));
                }
            });
    }

    @Override public boolean onSupportNavigateUp() { finish(); return true; }
}
