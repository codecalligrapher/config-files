import gradio as gr

with gr.Blocks(title="Job Hunt Agents") as page:
    gr.Markdown(
        "## Job Hunt Agents\nUpload your CV (PDF) + job link → choose what to generate."
    )

page.launch(share=False, debug=True)
