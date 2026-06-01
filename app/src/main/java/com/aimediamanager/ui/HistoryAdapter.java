package com.aimediamanager.ui;

import android.view.*;
import android.widget.*;
import androidx.annotation.NonNull;
import androidx.recyclerview.widget.RecyclerView;
import com.aimediamanager.R;
import com.aimediamanager.models.SearchEntry;

import java.util.List;

public class HistoryAdapter extends RecyclerView.Adapter<HistoryAdapter.VH> {

    public interface OnItemClick {
        void onClick(SearchEntry entry);
    }

    private List<SearchEntry> items;
    private final OnItemClick listener;

    public HistoryAdapter(List<SearchEntry> items, OnItemClick listener) {
        this.items = items;
        this.listener = listener;
    }

    public void update(List<SearchEntry> newItems) {
        this.items = newItems;
        notifyDataSetChanged();
    }

    @NonNull
    @Override
    public VH onCreateViewHolder(@NonNull ViewGroup parent, int viewType) {
        View v = LayoutInflater.from(parent.getContext())
                .inflate(R.layout.item_history, parent, false);
        return new VH(v);
    }

    @Override
    public void onBindViewHolder(@NonNull VH h, int pos) {
        SearchEntry e = items.get(pos);

        h.tvTopic.setText("🔍 " + e.topic);

        String ts = (e.timestamp != null && e.timestamp.length() >= 10)
                ? e.timestamp.substring(0, 10) : "";

        h.tvTimestamp.setText(ts);
        h.tvCount.setText(e.result_count + " results");

        h.itemView.setOnClickListener(v -> listener.onClick(e));
    }

    @Override
    public int getItemCount() {
        return items != null ? items.size() : 0;
    }

    static class VH extends RecyclerView.ViewHolder {
        TextView tvTopic, tvTimestamp, tvCount;

        VH(View v) {
            super(v);
            tvTopic = v.findViewById(R.id.tvTopic);
            tvTimestamp = v.findViewById(R.id.tvTimestamp);
            tvCount = v.findViewById(R.id.tvCount);
        }
    }
}