package com.aimediamanager.ui;

import android.view.*;
import android.widget.*;
import androidx.annotation.NonNull;
import androidx.recyclerview.widget.RecyclerView;
import com.aimediamanager.R;
import com.aimediamanager.models.TrendItem;

import java.util.List;
import java.util.Locale;

public class TrendAdapter extends RecyclerView.Adapter<TrendAdapter.VH> {

    public interface OnItemClick {
        void onClick(TrendItem item);
    }

    private List<TrendItem> items;
    private final OnItemClick listener;

    public TrendAdapter(List<TrendItem> items, OnItemClick listener) {
        this.items = items;
        this.listener = listener;
    }

    public void update(List<TrendItem> newItems) {
        this.items = newItems;
        notifyDataSetChanged();
    }

    @NonNull
    @Override
    public VH onCreateViewHolder(@NonNull ViewGroup parent, int viewType) {
        View v = LayoutInflater.from(parent.getContext())
                .inflate(R.layout.item_trend, parent, false);
        return new VH(v);
    }

    @Override
    public void onBindViewHolder(@NonNull VH h, int pos) {
        TrendItem item = items.get(pos);

        h.tvTitle.setText(item.title);
        h.tvPlatform.setText(item.platform);
        h.tvScore.setText(String.format(Locale.getDefault(), "%.1f", item.trend_score));

        String views = item.views > 0
                ? formatCount(item.views) + " views"
                : item.upvotes > 0
                ? formatCount(item.upvotes) + " upvotes" : "";

        h.tvMeta.setText(views);

        h.itemView.setOnClickListener(v -> listener.onClick(item));
    }

    @Override
    public int getItemCount() {
        return items != null ? items.size() : 0;
    }

    static class VH extends RecyclerView.ViewHolder {
        TextView tvTitle, tvPlatform, tvScore, tvMeta;

        VH(View v) {
            super(v);
            tvTitle = v.findViewById(R.id.tvTitle);
            tvPlatform = v.findViewById(R.id.tvPlatform);
            tvScore = v.findViewById(R.id.tvScore);
            tvMeta = v.findViewById(R.id.tvMeta);
        }
    }

    private String formatCount(long n) {
        if (n >= 1_000_000) return String.format(Locale.getDefault(), "%.1fM", n / 1_000_000.0);
        if (n >= 1_000) return String.format(Locale.getDefault(), "%.1fK", n / 1_000.0);
        return String.valueOf(n);
    }
}