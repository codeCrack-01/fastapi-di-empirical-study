from pptx import Presentation
from pptx.util import Inches

prs = Presentation()
title_slide_layout = prs.slide_layouts[0]
slide = prs.slides.add_slide(title_slide_layout)
title = slide.shapes.title
subtitle = slide.placeholders[1]
title.text = "Empirical Study of DI in FastAPI: Experimental Design & Results"
subtitle.text = "Design, Selection, Model, Runs, Checks, Results, Limitations"
prs.save('/home/zain_khan/Documents/Fall\'26/research_fastapi/docs/experimental_presentation.pptx')
print('ok')
