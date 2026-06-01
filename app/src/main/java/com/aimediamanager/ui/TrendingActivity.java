package com.aimediamanager.ui;
import androidx.recyclerview.widget.DividerItemDecoration;
import android.content.Intent;
import android.os.Bundle;
import android.view.*;
import android.widget.*;
import androidx.appcompat.app.AppCompatActivity;
import androidx.recyclerview.widget.LinearLayoutManager;
import androidx.recyclerview.widget.RecyclerView;
import androidx.swiperefreshlayout.widget.SwipeRefreshLayout;
import com.aimediamanager.R;
import com.aimediamanager.models.TrendsResponse;
import com.aimediamanager.models.TrendItem;
import com.aimediamanager.network.ApiClient;
import com.aimediamanager.utils.UiUtils;
import retrofit2.Call;
import retrofit2.Callback;
import retrofit2.Response;
import java.util.ArrayList;
import java.util.List;

public class TrendingActivity extends AppCompatActivity {

    private RecyclerView         recycler;
    private SwipeRefreshLayout   swipeRefresh;
    private TextView             tvEmpty;
    private ProgressBar          progressBar;
    private TrendAdapter         adapter;
    private String               activeSource = "all";

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_trending);
        setSupportActionBar(findViewById(R.id.toolbar));
        if (getSupportActionBar() != null) {
            getSupportActionBar().setDisplayHomeAsUpEnabled(true);
            getSupportActionBar().setTitle("🔥 Trending Now");
        }

        recycler     = findViewById(R.id.recyclerTrends);
        swipeRefresh = findViewById(R.id.swipeRefresh);
        tvEmpty      = findViewById(R.id.tvEmpty);
        progressBar  = findViewById(R.id.progressBar);

        adapter = new TrendAdapter(new ArrayList<>(), item -> {
            Intent intent = new Intent(this, IdeasActivity.class);
            intent.putExtra("topic", item.title);
            startActivity(intent);
        });
        recycler.setLayoutManager(new LinearLayoutManager(this));
        recycler.setAdapter(adapter);
        recycler.addItemDecoration(new DividerItemDecoration(this, DividerItemDecoration.VERTICAL));

        swipeRefresh.setOnRefreshListener(this::loadTrends);
        swipeRefresh.setColorSchemeResources(R.color.accent);

        setupSourceFilter();
        loadTrends();
    }

    private void setupSourceFilter() {
        com.google.android.material.chip.ChipGroup chipGroup = findViewById(R.id.chipGroupSource);
        String[] sources = {"all", "youtube", "reddit", "news"};
        String[] labels  = {"All", "YouTube", "Reddit", "News"};
        for (int i = 0; i < sources.length; i++) {
            final String src = sources[i];
            com.google.android.material.chip.Chip chip =
                new com.google.android.material.chip.Chip(this);
            chip.setText(labels[i]);
            chip.setCheckable(true);
            chip.setChecked(i == 0);
            chip.setOnClickListener(v -> { activeSource = src; loadTrends(); });
            chipGroup.addView(chip);
        }
    }

    private void loadTrends() {
        UiUtils.setVisible(progressBar, true);
        UiUtils.setVisible(tvEmpty, false);
        ApiClient.getInstance().api().getTrends(30, activeSource)
                .enqueue(new Callback<TrendsResponse>() {
            @Override public void onResponse(Call<TrendsResponse> call,
                                              Response<TrendsResponse> response) {
                runOnUiThread(() -> {
                    swipeRefresh.setRefreshing(false);
                    UiUtils.setVisible(progressBar, false);
                    if (response.isSuccessful() && response.body() != null
                            && response.body().success) {
                        List<TrendItem> items = response.body().data.trends;
                        adapter.update(items);
                        UiUtils.setVisible(tvEmpty, items.isEmpty());
                    } else {
                        UiUtils.showSnackbar(recycler, "Failed to load trends");
                        UiUtils.setVisible(tvEmpty, true);
                    }
                });
            }
            @Override public void onFailure(Call<TrendsResponse> call, Throwable t) {
                runOnUiThread(() -> {
                    swipeRefresh.setRefreshing(false);
                    UiUtils.setVisible(progressBar, false);
                    UiUtils.showSnackbar(recycler, "Network error: " + t.getMessage());
                    UiUtils.setVisible(tvEmpty, true);
                });
            }
        });
    }

    @Override public boolean onSupportNavigateUp() { finish(); return true; }
}
