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
import com.aimediamanager.models.IdeasResponse;
import com.aimediamanager.models.IdeaItem;
import com.aimediamanager.network.ApiClient;
import com.aimediamanager.utils.UiUtils;
import retrofit2.Call;
import retrofit2.Callback;
import retrofit2.Response;
import java.util.ArrayList;
import java.util.List;

public class IdeasActivity extends AppCompatActivity {

    private RecyclerView       recycler;
    private SwipeRefreshLayout swipeRefresh;
    private ProgressBar        progressBar;
    private TextView           tvEmpty, tvTopicLabel;
    private IdeaAdapter        adapter;
    private String             topic;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_ideas);
        setSupportActionBar(findViewById(R.id.toolbar));
        if (getSupportActionBar() != null) getSupportActionBar().setDisplayHomeAsUpEnabled(true);

        topic = getIntent().getStringExtra("topic");
        if (topic == null || topic.isEmpty()) topic = "general";

        tvTopicLabel = findViewById(R.id.tvTopicLabel);
        recycler     = findViewById(R.id.recyclerIdeas);
        swipeRefresh = findViewById(R.id.swipeRefresh);
        progressBar  = findViewById(R.id.progressBar);
        tvEmpty      = findViewById(R.id.tvEmpty);

        tvTopicLabel.setText("💡 Ideas for: " + topic);
        if (getSupportActionBar() != null) getSupportActionBar().setTitle(topic);

        adapter = new IdeaAdapter(new ArrayList<>(), idea -> openScriptScreen(idea.title));
        recycler.setLayoutManager(new LinearLayoutManager(this));
        recycler.setAdapter(adapter);
        recycler.addItemDecoration(new DividerItemDecoration(this, DividerItemDecoration.VERTICAL));

        swipeRefresh.setOnRefreshListener(this::loadIdeas);
        swipeRefresh.setColorSchemeResources(R.color.accent);

        loadIdeas();
    }

    private void loadIdeas() {
        UiUtils.setVisible(progressBar, true);
        UiUtils.setVisible(tvEmpty, false);
        ApiClient.getInstance().api().getIdeas(topic, 30)
                .enqueue(new Callback<IdeasResponse>() {
            @Override public void onResponse(Call<IdeasResponse> call,
                                              Response<IdeasResponse> response) {
                runOnUiThread(() -> {
                    swipeRefresh.setRefreshing(false);
                    UiUtils.setVisible(progressBar, false);
                    if (response.isSuccessful() && response.body() != null
                            && response.body().success) {
                        List<IdeaItem> ideas = response.body().data.ideas;
                        adapter.update(ideas);
                        UiUtils.setVisible(tvEmpty, ideas.isEmpty());
                    } else {
                        UiUtils.showSnackbar(recycler, "Failed to load ideas");
                        UiUtils.setVisible(tvEmpty, true);
                    }
                });
            }
            @Override public void onFailure(Call<IdeasResponse> call, Throwable t) {
                runOnUiThread(() -> {
                    swipeRefresh.setRefreshing(false);
                    UiUtils.setVisible(progressBar, false);
                    UiUtils.showSnackbar(recycler, "Network error: " + t.getMessage());
                    UiUtils.setVisible(tvEmpty, true);
                });
            }
        });
    }

    private void openScriptScreen(String idea) {
        Intent intent = new Intent(this, ScriptActivity.class);
        intent.putExtra("topic", topic);
        intent.putExtra("idea", idea);
        startActivity(intent);
    }

    @Override public boolean onSupportNavigateUp() { finish(); return true; }
}
