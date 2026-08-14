# charts/chart_generator.py
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import os
import logging
from datetime import datetime
from charts.price_data import get_price_history
from config import CHARTS_DIR

logger = logging.getLogger("FinanceNewsAgent.ChartGenerator")
os.makedirs(CHARTS_DIR, exist_ok=True)

# Aesthetic parameters for premium dark-themed charts
THEME_BG = "#0b0f19"      # Deep slate/dark navy
THEME_PANEL = "#111827"   # Slightly lighter gray-dark
THEME_TEXT = "#f8fafc"    # Off-white
THEME_MUTED = "#64748b"   # Muted gray for grids/spines
THEME_PRIMARY = "#3b82f6" # Vibrant blue
THEME_SUCCESS = "#10b981" # Emerald green
THEME_DANGER = "#f43f5e"  # Rose red

def _apply_premium_styling(fig, ax, title):
    """
    Applies custom premium styling to a matplotlib figure and axes.
    """
    fig.patch.set_facecolor(THEME_BG)
    ax.set_facecolor(THEME_BG)
    
    # Hide top and right spines
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    
    # Color remaining spines
    ax.spines["left"].set_color(THEME_MUTED)
    ax.spines["bottom"].set_color(THEME_MUTED)
    
    # Grid lines
    ax.grid(True, linestyle="--", alpha=0.15, color=THEME_TEXT)
    
    # Tick colors
    ax.tick_params(colors=THEME_TEXT, which="both", labelsize=9)
    ax.xaxis.label.set_color(THEME_TEXT)
    ax.yaxis.label.set_color(THEME_TEXT)
    
    # Title
    ax.set_title(title, fontsize=14, weight="bold", color=THEME_TEXT, pad=15)

def generate_price_trend_chart(entity_name, period="3mo"):
    """
    Generates a premium price trend line chart for a given stock/index.
    """
    hist = get_price_history(entity_name, period=period)
    if hist is None or hist.empty:
        logger.error(f"Cannot generate chart for {entity_name} due to empty data.")
        return None
        
    try:
        fig, ax = plt.subplots(figsize=(9, 5), dpi=150)
        
        prices = hist["Close"]
        dates = hist.index
        
        # Determine color based on overall direction
        price_change = prices.iloc[-1] - prices.iloc[0]
        line_color = THEME_SUCCESS if price_change >= 0 else THEME_DANGER
        
        # Plot line and gradient area fill
        ax.plot(dates, prices, linewidth=2.5, color=line_color, label="Close Price")
        ax.fill_between(dates, prices, prices.min(), alpha=0.1, color=line_color)
        
        # Apply style
        title_text = f"{entity_name.upper()} — Price Trend ({period})"
        _apply_premium_styling(fig, ax, title_text)
        
        # Y-Axis Formatting (Indian Rupee symbol)
        ax.set_ylabel("Price in ₹", labelpad=8)
        ax.yaxis.set_major_formatter(mticker.FormatStrFormatter("₹%.0f"))
        
        # X-Axis formatting
        fig.autofmt_xdate()
        fig.tight_layout()
        
        # Save PNG file
        safe_entity_name = entity_name.replace(" ", "_").replace("^", "").strip()
        filename = f"{CHARTS_DIR}/{safe_entity_name}_{datetime.now().date()}.png"
        fig.savefig(filename, facecolor=fig.get_facecolor(), edgecolor="none")
        plt.close(fig)
        
        pct_change = ((prices.iloc[-1] - prices.iloc[0]) / prices.iloc[0]) * 100
        logger.info(f"Price trend chart successfully generated and saved to {filename}")
        
        return {
            "path": filename,
            "alt": f"{entity_name} price trend over {period}",
            "caption": f"{entity_name} Closed at ₹{prices.iloc[-1]:.2f} ({pct_change:+.2f}% change over {period})"
        }
    except Exception as e:
        logger.error(f"Error generating price chart for '{entity_name}': {e}")
        return None

def generate_comparison_chart(entities_pct_change: dict, title="Sector Performance Comparison"):
    """
    Generates a premium bar chart showing comparison of performance.
    """
    if not entities_pct_change:
        return None
        
    try:
        fig, ax = plt.subplots(figsize=(9, 5), dpi=150)
        
        names = list(entities_pct_change.keys())
        values = list(entities_pct_change.values())
        
        # Distinct green/red bar colors
        colors = [THEME_SUCCESS if v >= 0 else THEME_DANGER for v in values]
        
        bars = ax.bar(names, values, color=colors, width=0.6, edgecolor=THEME_BG, linewidth=1)
        
        # Add a baseline
        ax.axhline(0, color=THEME_MUTED, linewidth=1, linestyle="-", alpha=0.5)
        
        # Apply style
        _apply_premium_styling(fig, ax, title)
        ax.set_ylabel("Percentage Change (%)", labelpad=8)
        ax.yaxis.set_major_formatter(mticker.PercentFormatter())
        
        # Add labels on top/bottom of bars
        for bar in bars:
            height = bar.get_height()
            label_y = height + (1 if height >= 0 else -2)
            ax.annotate(
                f"{height:+.1f}%",
                xy=(bar.get_x() + bar.get_width() / 2, label_y),
                xytext=(0, 3 if height >= 0 else -10),
                textcoords="offset points",
                ha="center", 
                va="bottom",
                color=THEME_TEXT, 
                fontsize=8,
                weight="bold"
            )
            
        fig.tight_layout()
        
        # Save PNG file
        safe_title = title.replace(" ", "_").strip()
        filename = f"{CHARTS_DIR}/comparison_{datetime.now().date()}_{abs(hash(safe_title))%10000}.png"
        fig.savefig(filename, facecolor=fig.get_facecolor(), edgecolor="none")
        plt.close(fig)
        
        logger.info(f"Comparison chart successfully generated and saved to {filename}")
        return {
            "path": filename,
            "alt": title,
            "caption": title
        }
    except Exception as e:
        logger.error(f"Error generating comparison chart: {e}")
        return None
