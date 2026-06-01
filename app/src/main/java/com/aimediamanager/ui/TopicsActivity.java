package com.aimediamanager.ui;

import com.aimediamanager.R;

import android.content.Intent;
import android.os.Bundle;
import android.text.Editable;
import android.text.TextWatcher;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.*;

import androidx.appcompat.app.AlertDialog;
import androidx.appcompat.app.AppCompatActivity;
import androidx.recyclerview.widget.LinearLayoutManager;
import androidx.recyclerview.widget.RecyclerView;

import com.aimediamanager.network.ApiClient;
import com.aimediamanager.models.*;
import com.aimediamanager.utils.PreferencesManager;

import java.util.ArrayList;
import java.util.List;

import retrofit2.Call;
import retrofit2.Callback;
import retrofit2.Response;

public class TopicsActivity extends AppCompatActivity {

    private RecyclerView topicsRecyclerView;
    private RecyclerView searchRecyclerView;
    private EditText searchInput;
    private ImageView searchButton;
    private ImageView settingsButton;
    private ProgressBar progressBar;
    private TextView emptyText;
    private LinearLayout searchLayout;

    private final List<TrendItem> topics = new ArrayList<>();
    private final List<TrendItem> searchResults = new ArrayList<>();

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_topics);

        initViews();
        setupRecyclerViews();
        setupSearch();

        ApiClient.initIfNeeded(this);
        loadTopics();
    }

    private void initViews() {
        topicsRecyclerView = findViewById(R.id.topicsRecyclerView);
        searchRecyclerView = findViewById(R.id.searchRecyclerView);
        searchInput        = findViewById(R.id.searchInput);
        searchButton       = findViewById(R.id.searchButton);
        settingsButton     = findViewById(R.id.settingsButton);
        progressBar        = findViewById(R.id.progressBar);
        emptyText          = findViewById(R.id.emptyText);
        searchLayout       = findViewById(R.id.searchLayout);

        settingsButton.setOnClickListener(v -> showServerSettings());
    }

    private void setupRecyclerViews() {
        topicsRecyclerView.setLayoutManager(new LinearLayoutManager(this));
        searchRecyclerView.setLayoutManager(new LinearLayoutManager(this));
    }

    private void setupSearch() {
        searchButton.setOnClickListener(v -> performSearch());

        searchInput.setOnEditorActionListener((v, actionId, event) -> {
            performSearch();
            return true;
        });

        searchInput.addTextChangedListener(new TextWatcher() {
            @Override public void beforeTextChanged(CharSequence s, int a, int b, int c) {}
            @Override public void afterTextChanged(Editable s) {}
            @Override public void onTextChanged(CharSequence s, int a, int b, int c) {
                if (s.length() == 0) searchLayout.setVisibility(View.GONE);
            }
        });
    }

    private void loadTopics() {
        progressBar.setVisibility(View.VISIBLE);

        ApiClient.getInstance().api().getTrends(20, "all")
                .enqueue(new Callback<TrendsResponse>() {

                    @Override
                    public void onResponse(Call<TrendsResponse> call, Response<TrendsResponse> response) {
                        progressBar.setVisibility(View.GONE);

                        if (response.isSuccessful() && response.body() != null) {
                            topics.clear();
                            topics.addAll(response.body().data.trends);
                            displayTopics(topics);
                        } else {
                            emptyText.setVisibility(View.VISIBLE);
                        }
                    }

                    @Override
                    public void onFailure(Call<TrendsResponse> call, Throwable t) {
                        progressBar.setVisibility(View.GONE);
                        emptyText.setVisibility(View.VISIBLE);
                        emptyText.setText("Error: " + t.getMessage());
                    }
                });
    }

    private void performSearch() {
        String query = searchInput.getText().toString().trim();
        if (query.isEmpty()) return;

        progressBar.setVisibility(View.VISIBLE);

        ApiClient.getInstance().api().getIdeas(query, 10)
                .enqueue(new Callback<IdeasResponse>() {

                    @Override
                    public void onResponse(Call<IdeasResponse> call, Response<IdeasResponse> response) {
                        progressBar.setVisibility(View.GONE);

                        if (response.isSuccessful() && response.body() != null) {
                            searchResults.clear();

                            for (IdeaItem i : response.body().data.ideas) {
                                TrendItem t = new TrendItem();
                                t.title = i.title;
                                t.trend_score = i.trend_score;
                                searchResults.add(t);
                            }

                            displaySearchResults(searchResults);
                        }
                    }

                    @Override
                    public void onFailure(Call<IdeasResponse> call, Throwable t) {
                        progressBar.setVisibility(View.GONE);
                        Toast.makeText(TopicsActivity.this,
                                "Search failed", Toast.LENGTH_SHORT).show();
                    }
                });
    }

    private void displayTopics(List<TrendItem> list) {
        topicsRecyclerView.setAdapter(new TopicAdapter(list, item -> {
            Intent i = new Intent(this, IdeasActivity.class);
            i.putExtra("topic", item.title);
            startActivity(i);
        }));
    }

    private void displaySearchResults(List<TrendItem> list) {
        searchLayout.setVisibility(View.VISIBLE);

        searchRecyclerView.setAdapter(new TopicAdapter(list, item -> {
            Intent i = new Intent(this, IdeasActivity.class);
            i.putExtra("topic", item.title);
            startActivity(i);
        }));
    }

    private void showServerSettings() {
        PreferencesManager pm = new PreferencesManager(this);

        View dialogView = LayoutInflater.from(this)
                .inflate(R.layout.dialog_server, null);

        EditText ipInput   = dialogView.findViewById(R.id.dialogIpInput);
        EditText portInput = dialogView.findViewById(R.id.dialogPortInput);

        ipInput.setText(pm.getServerIp());
        portInput.setText(String.valueOf(pm.getServerPort()));

        new AlertDialog.Builder(this)
                .setTitle("Server Settings")
                .setView(dialogView)
                .setPositiveButton("Save", (d, w) -> {

                    String ip = ipInput.getText().toString();
                    int port = Integer.parseInt(portInput.getText().toString());

                    pm.saveServerConfig(ip, port);
                    ApiClient.init(this, ip, port);
                    loadTopics();

                })
                .setNegativeButton("Cancel", null)
                .show();
    }

    // ── Adapter ─────────────────────────────────────────
    static class TopicAdapter extends RecyclerView.Adapter<TopicAdapter.VH> {

        interface Click { void onClick(TrendItem item); }

        private final List<TrendItem> list;
        private final Click click;

        TopicAdapter(List<TrendItem> l, Click c) {
            list = l;
            click = c;
        }

        @Override
        public VH onCreateViewHolder(ViewGroup p, int v) {
            return new VH(LayoutInflater.from(p.getContext())
                    .inflate(R.layout.item_topic, p, false));
        }

        @Override
        public void onBindViewHolder(VH h, int i) {
            TrendItem t = list.get(i);
            h.title.setText(t.title);
            h.score.setText(String.valueOf((int) t.trend_score));
            h.itemView.setOnClickListener(v -> click.onClick(t));
        }

        @Override public int getItemCount() { return list.size(); }

        static class VH extends RecyclerView.ViewHolder {
            TextView title, score;
            VH(View v) {
                super(v);
                title = v.findViewById(R.id.topicText);
                score = v.findViewById(R.id.scoreText);
            }
        }
    }
}

