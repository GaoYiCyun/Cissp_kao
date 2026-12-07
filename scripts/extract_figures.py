import os
import json
import sys
import fitz  # PyMuPDF
from PIL import Image
import io

# final_crop_boxes is the exact coordinates. 
CROP_BOXES = json.load(open('handoff/work/03/final_crop_boxes.json'))
PDF_PATH = "CISSP/鸿鹄论坛_CISSP Official (ISC)2 Practice Tests英文（第3版）p.pdf"
OUT_DIR = "figures"

# PDF points, with pages numbered from zero. The diagrams on page 226
# have separate published PNGs for each question.
DIRECTORY_DIAGRAM = (226, (112.4702, 67.25023, 424.499, 297))
REVISED_BOXES = {
    27: (28, (195, 145, 324, 205)),
    28: (28, (77, 304, 457, 603)),
    417: (122, (135, 315, 399, 531)),
    518: (146, (85, 230, 414, 497)),
    647: (176, (118, 493, 420, 628)),
    794: (213, (172, 197, 353, 368)),
    841: DIRECTORY_DIAGRAM,
    842: DIRECTORY_DIAGRAM,
    843: DIRECTORY_DIAGRAM,
    859: (230, (147, 212, 390, 412)),
    1133: (294, (99, 113, 438, 439)),
}
TRIM_TOP = {
    62, 81, 85, 88, 166, 173, 212, 226, 234, 245, 275, 389, 414,
    434, 490, 492, 544, 551, 631, 652, 756, 773, 776,
}
REVISED_IDS = TRIM_TOP | REVISED_BOXES.keys() | {782}


def save_revised_figure(doc, qid, out_path):
    if qid == 782:
        # Export the native CryptoLocker screenshot from page 210.
        pix = fitz.Pixmap(doc, 644)
    else:
        if qid in TRIM_TOP:
            box = CROP_BOXES[str(qid)][0]
            page_number = box["pno"]
            rect = fitz.Rect(box["rect"])
            rect.y0 += 5  # 10 pixels at the published resolution
        else:
            page_number, rect = REVISED_BOXES[qid]
        pix = doc[page_number].get_pixmap(matrix=fitz.Matrix(2, 2), clip=rect)
    img = Image.open(io.BytesIO(pix.tobytes("png")))
    img.save(out_path, format="PNG", optimize=True)
    if qid != 782 and os.path.getsize(out_path) > 400000:
        img.convert("RGB").quantize(colors=256).save(out_path, optimize=True)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    if sys.argv[1:] == ["--recrop"]:
        with fitz.open(PDF_PATH) as doc:
            for qid in sorted(REVISED_IDS):
                save_revised_figure(doc, qid, f"{OUT_DIR}/{qid}.png")
        return
    os.makedirs("handoff/work/03", exist_ok=True)
    
    with open("content/official_practice_tests_3rd_clean_en.json", "r", encoding="utf-8") as f:
        questions = json.load(f)
        
    with open("handoff/20261008-03-figures.items.json", "r", encoding="utf-8") as f:
        original_items = json.load(f)
        
    cands = set([int(x.strip()) for x in open('handoff/03-figure-candidates.txt') if x.strip().isdigit()])
    for item in original_items:
        cands.update(item.get('scenario_question_ids', []))
        
    doc = fitz.open(PDF_PATH)
    inventory = []
    
    # original_items has the grouping. 
    # candidates are single items unless they are in original_items
    group_map = {}
    for item in original_items:
        first = item['scenario_question_ids'][0]
        for qid in item['scenario_question_ids']:
            group_map[qid] = first
            
    figures_json = {}
    skipped_json = {}
    
    for qid in sorted(list(cands)):
        q_str = str(qid)
        if q_str in CROP_BOXES:
            # needs figure
            first_id = group_map.get(qid, qid)
            out_path = f"figures/{first_id}.png"
            
            # crop it
            if not os.path.exists(out_path) and first_id in REVISED_IDS:
                save_revised_figure(doc, first_id, out_path)
            elif not os.path.exists(out_path):
                bboxes = CROP_BOXES[q_str]
                # Fix specific bounds
                overrides = {
                    "908": {"pno": 240, "rect": [150, 455, 380, 520]},
                    "1043": {"pno": 270, "rect": [150, 395, 400, 575]},
                    "1178": {"pno": 305, "rect": [185, 280, 340, 405]},
                    "880": {"pno": 234, "rect": [115, 340, 420, 620]},
                    "1232": {"pno": 317, "rect": [120, 65, 405, 300]},
                    "749": {"pno": 202, "rect": [90, 278, 241, 309]}, 
                    "1299": {"pno": 331, "rect": [145, 190, 380, 255.5]}
                }
                if q_str in overrides:
                    bboxes = [overrides[q_str]]

                pno = bboxes[0]['pno']
                rects = [fitz.Rect(b['rect']) for b in bboxes if b['pno'] == pno]
                union_rect = rects[0]
                for r in rects[1:]:
                    union_rect = union_rect | r
                    
                page = doc[pno]
                pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), clip=union_rect)
                
                png_bytes = pix.tobytes("png")
                img = Image.open(io.BytesIO(png_bytes))
                img.save(out_path, format="PNG", optimize=True)
                
                if os.path.getsize(out_path) > 400000:
                    img = img.convert("RGB").quantize(colors=256)
                    img.save(out_path, format="PNG", optimize=True)
                
            figures_json[str(qid)] = out_path
            inventory.append({"id": qid, "needs_figure": True})
        else:
            skipped_json[str(qid)] = "No figure found or verified as not needed"
            inventory.append({"id": qid, "needs_figure": False})
            
    with open("handoff/work/03/figure_inventory.json", "w", encoding="utf-8") as f:
        json.dump(inventory, f, indent=2)
        
    with open("content/official_bank_figures.json", "w", encoding="utf-8") as f:
        json.dump(figures_json, f, indent=2)
        
    with open("content/official_bank_figures_skipped.json", "w", encoding="utf-8") as f:
        json.dump(skipped_json, f, indent=2, ensure_ascii=False)
        
    # fix text
    fixes = {
        "108": {
            "q_en": "Helen’s company uses a simple data lifecycle as shown in the figure here. What stage should come first in their data lifecycle?",
            "q": "海倫的公司使用如圖所示的簡單資料生命週期。他們的資料生命週期中應該首先出現哪個階段？"
        },
        "247": {
            "q_en": "In the ring protection model shown here, what ring contains the operating system's kernel?",
            "q": "在如下圖所示的環保護模型中，哪個環包含作業系統的核心？"
        }
    }
    if not os.path.exists("content/official_bank_figure_text_fixes.json"):
        with open("content/official_bank_figure_text_fixes.json", "w", encoding="utf-8") as f:
            json.dump(fixes, f, indent=2, ensure_ascii=False)
        
if __name__ == "__main__":
    main()
