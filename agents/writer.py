# agents/writer.py
import logging
from agents.llm import get_llm
from images.unsplash_client import get_blog_image
from images.query_map import get_image_query, classify_article_category
from langchain_core.prompts import ChatPromptTemplate

logger = logging.getLogger("FinanceNewsAgent.Writer")

WRITER_PROMPT = ChatPromptTemplate.from_template("""
You are a skilled financial journalist writing for Indian retail investors,
business owners, and finance enthusiasts.

Research dossier:
{dossier}

Verified facts (use these numbers/dates exactly — do not alter them):
{fact_sheet}

{chart_context}

Requirements:
- Catchy, clear title; short engaging intro; well-organized subheadings.
- If a chart is available, insert the placeholder [CHART] at the single best paragraph point.
- Explain jargon simply; include a "Why it matters to you" section.
- Close with a brief, balanced outlook.
- Do NOT give buy/sell recommendations, target prices, or guaranteed-return language.
- Write entirely in your own words — do not copy phrasing from any source.
- Output in Markdown, ~600-900 words.
""")

DISCLAIMER = (
    "\n\n---\n*This article is for informational purposes only and does not "
    "constitute investment advice. Past performance is not indicative of future "
    "results. Please consult a registered financial advisor before making "
    "investment decisions.*"
)

def writer_node(state):
    logger.info("Writer node starting...")
    chart = state.get("chart")
    
    if chart:
        chart_context = f"A chart is available for this article: {chart['caption']}. Reference it naturally and make sure to include [CHART] on a line by itself where the chart should be visualised."
    else:
        chart_context = "No chart is available — do not reference one or include the [CHART] placeholder."

    llm = get_llm(temperature=0.6)
    chain = WRITER_PROMPT | llm
    
    try:
        result = chain.invoke({
            "dossier": state["dossier"],
            "fact_sheet": state.get("fact_sheet", ""),
            "chart_context": chart_context,
        })
        blog_md = result.content
    except Exception as e:
        logger.error(f"LLM call failed in writer node: {e}")
        blog_md = f"# Market Report: {state['current_article']['title']}\n\n{state['dossier']}"

    # Insert chart in Markdown if generated
    if chart:
        # Resolve chart path relative to workspace or pending folder
        # Make the chart path display relative or markdown-friendly
        # Since the chart is generated in outputs/charts/ relative to root:
        # e.g., outputs/charts/RELIANCE_2026-08-14.png
        # In draft markdown, let's keep it relative so standard readers can load it.
        # Outputs are inoutputs/charts/ but pending drafts are saved in pending/*.md.
        # So to reference outputs/charts/ from pending/, the relative path is ../outputs/charts/...
        # Let's adjust it!
        # The outputs/ folder is at the root. If we open draft in root, path is outputs/charts/
        # Let's use '../outputs/charts/' or absolute/relative according to final location.
        # If published, the files are in outputs/ and charts are in outputs/charts/.
        # So the relative path from outputs/*.md to outputs/charts/ is './charts/'.
        # Since outputs/ is the parent directory:
        # outputs/
        #   charts/
        #   post.md
        # Thus, in the published post, the path is charts/filename.png.
        # If the file is in pending/ (e.g. pending/post.md), the path to outputs/charts/ is '../outputs/charts/filename.png'.
        # Let's write the path relative to the final published output folder which is 'charts/filename.png'
        # but keep absolute/relative correct. Let's make it show '../outputs/charts/filename' for draft preview, 
        # or just make it relative to the root: 'outputs/charts/filename.png' or '../outputs/charts/filename.png'.
        # Let's look at the generated chart file path: outputs/charts/RELIANCE_2026-08-14.png.
        # Let's extract the base filename and construct a relative path:
        chart_filename = chart["path"].split("/")[-1] if "/" in chart["path"] else chart["path"].split("\\")[-1]
        
        # When published to outputs/, the markdown sits next to charts/ folder.
        # So the published path will be charts/chart_filename.png
        # During pending draft stage, the draft sits in pending/ and needs to reference ../outputs/charts/chart_filename.png.
        # Let's use '../outputs/charts/' for the pending draft markdown so it renders properly in review.
        # We can also handle this by mapping the path.
        # Let's make it:
        draft_chart_path = f"../outputs/charts/{chart_filename}"
        
        chart_md = f"\n\n![{chart['alt']}]({draft_chart_path})\n*{chart['caption']}*\n\n"
        
        if "[CHART]" in blog_md:
            blog_md = blog_md.replace("[CHART]", chart_md)
        else:
            # Append if placeholder not found
            blog_md = blog_md + chart_md

    # Append regulatory compliance disclaimer
    blog_md += DISCLAIMER
    state["blog_markdown"] = blog_md
    
    # 5. Fetch Cover Image from Unsplash based on category mapping
    try:
        category = state["current_article"].get("category", "")
        if not category:
            category = classify_article_category(
                state["current_article"]["title"], 
                state["current_article"].get("summary", "")
            )
            state["current_article"]["category"] = category
            
        img_query = get_image_query(category)
        logger.info(f"Unsplash query for category '{category}': '{img_query}'")
        state["image"] = get_blog_image(img_query, category=category)
    except Exception as e:
        logger.error(f"Failed to fetch blog cover image: {e}")
        state["image"] = None
        
    logger.info("Writer node finished.")
    return state
