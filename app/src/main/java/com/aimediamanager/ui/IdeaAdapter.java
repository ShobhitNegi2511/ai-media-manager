package com.aimediamanager.ui;

import android.view.*;
import android.widget.*;
import androidx.annotation.NonNull;
import androidx.recyclerview.widget.RecyclerView;
import com.aimediamanager.R;
import com.aimediamanager.models.IdeaItem;

import java.util.List;
import java.util.Locale;

public class IdeaAdapter extends RecyclerView.Adapter<IdeaAdapter.VH> {

    public interface OnItemClick {
        void onClick(IdeaItem item);
    }

    private List<IdeaItem> items;
    private final OnItemClick listener;

    public IdeaAdapter(List<IdeaItem> items, OnItemClick listener) {
        this.items = items;
        this.listener = listener;
    }

    public void update(List<IdeaItem> newItems) {
        this.items = newItems;
        notifyDataSetChanged();
    }

    @NonNull
    @Override
    public VH onCreateViewHolder(@NonNull ViewGroup parent, int viewType) {
        View v = LayoutInflater.from(parent.getContext())
                .inflate(R.layout.item_idea, parent, false);
        return new VH(v);
    }

    @Override
    public void onBindViewHolder(@NonNull VH h, int pos) {
        IdeaItem item = items.get(pos);

        h.tvTitle.setText(item.title);
        h.tvPlatform.setText("📌 " + item.platform);
        h.tvScore.setText(String.format(Locale.getDefault(), "%.0f%%", item.trend_score));

        h.itemView.setOnClickListener(v -> listener.onClick(item));
    }

    @Override
    public int getItemCount() {
        return items != null ? items.size() : 0;
    }

    static class VH extends RecyclerView.ViewHolder {
        TextView tvTitle, tvPlatform, tvScore;

        VH(View v) {
            super(v);
            tvTitle = v.findViewById(R.id.tvTitle);
            tvPlatform = v.findViewById(R.id.tvPlatform);
            tvScore = v.findViewById(R.id.tvScore);
        }
    }
}