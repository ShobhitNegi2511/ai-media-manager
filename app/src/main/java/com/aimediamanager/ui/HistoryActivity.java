package com.aimediamanager.ui;

import android.content.Intent;
import android.os.Bundle;
import android.view.*;
import android.widget.*;
import androidx.appcompat.app.AppCompatActivity;
import androidx.recyclerview.widget.*;
import com.aimediamanager.R;
import com.aimediamanager.models.*;
import com.aimediamanager.network.ApiClient;
import com.aimediamanager.utils.UiUtils;
import retrofit2.Call;
import retrofit2.Callback;
import retrofit2.Response;
import java.util.ArrayList;
import java.util.List;

public class HistoryActivity extends AppCompatActivity {

    private RecyclerView recycler;
    private ProgressBar  progressBar;
    private TextView     tvEmpty;
    private HistoryAdapter adapter;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_history);
        setSupportActionBar(findViewById(R.id.toolbar));
        if (getSupportActionBar() != null) {
            getSupportActionBar().setDisplayHomeAsUpEnabled(true);
            getSupportActionBar().setTitle("📖 Search History");
        }

        recycler    = findViewById(R.id.recyclerHistory);
        progressBar = findViewById(R.id.progressBar);
        tvEmpty     = findViewById(R.id.tvEmpty);

        adapter = new HistoryAdapter(new ArrayList<>(), entry -> {
            Intent i = new Intent(this, IdeasActivity.class);
            i.putExtra("topic", entry.topic);
            startActivity(i);
        });
        recycler.setLayoutManager(new LinearLayoutManager(this));
        recycler.setAdapter(adapter);
        recycler.addItemDecoration(new DividerItemDecoration(this, DividerItemDecoration.VERTICAL));

        loadHistory();
    }

    private void loadHistory() {
        UiUtils.setVisible(progressBar, true);
        ApiClient.getInstance().api().getSearchHistory(50)
                .enqueue(new Callback<HistoryResponse>() {
            @Override public void onResponse(Call<HistoryResponse> call,
                                              Response<HistoryResponse> r) {
                runOnUiThread(() -> {
                    UiUtils.setVisible(progressBar, false);
                    if (r.isSuccessful() && r.body() != null && r.body().success) {
                        List<SearchEntry> rows = r.body().data.searches;
                        adapter.update(rows);
                        UiUtils.setVisible(tvEmpty, rows.isEmpty());
                    }
                });
            }
            @Override public void onFailure(Call<HistoryResponse> call, Throwable t) {
                runOnUiThread(() -> {
                    UiUtils.setVisible(progressBar, false);
                    UiUtils.showSnackbar(recycler, "Error: " + t.getMessage());
                });
            }
        });
    }

    @Override public boolean onSupportNavigateUp() { finish(); return true; }
}
