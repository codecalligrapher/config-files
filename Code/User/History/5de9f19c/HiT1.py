from ..agents.cvrewriteagent import CVRewriteAgent
import gradio as gr

with gr.Blocks(title="Job Hunt Agents") as page:
    gr.Markdown("# AGENT")

page.launch(share=False, debug=True)
