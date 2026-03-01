import os, io, json, time, zipfile, tempfile
import pandas as pd
import geopandas as gpd
import PIL.Image
from google import genai
from google.genai import types
from pyautocad import Autocad

class PropertyProcessor:
    def __init__(self, api_key):
        self.client = genai.Client(api_key=api_key)
        # Using flash 2.0 which is faster than 3-preview
        self.model = "gemini-2.0-flash" 

    def _prep_image(self, path):
        """Optimized for Speed and OCR Accuracy."""
        img = PIL.Image.open(path)
        if img.mode in ("RGBA", "P"): img = img.convert("RGB")
        
        # Use 1600 as a middle ground: better than 1024, way faster than 2500
        img.thumbnail((1600, 1600)) 
        buf = io.BytesIO()
        # 80 quality is the sweet spot for file size vs readability
        img.save(buf, format='JPEG', quality=80) 
        return buf.getvalue()

    def extract_vision(self, path):
        max_retries = 2 # Reduced retries to avoid long hangs
        for attempt in range(max_retries):
            try:
                print(f"[VISION] Analyzing: {os.path.basename(path)}...")
                data = self._prep_image(path)
                
                # Using your working prompt logic
                prompt = """
                EXTRACT TO JSON:
                - nid: National ID (top left)
                - type: 'ارض' or 'مبنى' based on checkboxes
                - full_name: name in the top right (Arabic)
                - ket3a_no, hod_no, build_no: Numbers from middle section
                - n_border, s_border, e_border, w_border: Directions (Arabic words)
                - description: Text from footer area
                If not found, leave as "".
                """
                
                res = self.client.models.generate_content(
                    model=self.model,
                    contents=[prompt, types.Part.from_bytes(data=data, mime_type="image/jpeg")],
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        temperature=0.1
                    )
                )
                
                data_obj = json.loads(res.text.strip())
                if isinstance(data_obj, list) and len(data_obj) > 0:
                    data_obj = data_obj[0]

                # --- VALIDATION: CRASH IF EMPTY TO TRIGGER RED X ---
                # Check if NID or Name is missing - if so, it's a fail.
                if not data_obj.get('nid') or not data_obj.get('full_name'):
                    print(f"⚠️ Validation Failed for {os.path.basename(path)}: Missing NID/Name")
                    raise Exception("Incomplete Data Extracted")

                print(f"✅ AI Extracted: {data_obj.get('full_name')}")
                return data_obj

            except Exception as e:
                print(f"❌ Attempt {attempt+1} Failed: {e}")
                if attempt == max_retries - 1:
                    raise Exception(f"Vision failed: {e}")
                time.sleep(2)
        
        return {}

    def extract_excel(self, path):
        try:
            df = pd.read_excel(path)
            # Support both X/Y and lat/long headers
            x_col = next((c for c in df.columns if c.lower() in ['x', 'lat', 'latitude']), None)
            y_col = next((c for c in df.columns if c.lower() in ['y', 'long', 'longitude']), None)
            
            if not x_col or not y_col: raise Exception("Coords not found in Excel")
            
            return {
                "latitude": float(df[x_col].mean()), 
                "longitude": float(df[y_col].mean())
            }
        except Exception as e: raise Exception(f"Excel Error: {e}")

    def extract_gis(self, path):
        try:
            with tempfile.TemporaryDirectory() as tmp:
                with zipfile.ZipFile(path, 'r') as z: z.extractall(tmp)
                shp = next((os.path.join(r, f) for r, _, fs in os.walk(tmp) for f in fs if f.endswith(".shp")), None)
                if not shp: raise Exception("No SHP found")
                gdf = gpd.read_file(shp)
                # Check for Shape_Area or calculate geometry area
                area = gdf['Shape_Area'].sum() if 'Shape_Area' in gdf.columns else gdf.geometry.area.sum()
                return {"gis_area": float(area)}
        except Exception as e: raise Exception(f"GIS Error: {e}")

    def extract_cad(self, path):
        try:
            acad = Autocad(create_if_not_exists=True)
            doc = acad.app.Documents.Open(os.path.abspath(path))
            time.sleep(2) 
            pts = []
            for obj in acad.iter_objects(['Dimension']):
                val = obj.TextOverride if obj.TextOverride else str(round(obj.Measurement, 2))
                pts.append({'v': val, 'x': obj.TextPosition[0], 'y': obj.TextPosition[1]})
            
            doc.Close(False)
            if not pts: return {}

            mx, my = sum(p['x'] for p in pts)/len(pts), sum(p['y'] for p in pts)/len(pts)
            res = {}
            for p in pts:
                lbl = ("north" if p['y']>my else "south") if abs(p['y']-my) > abs(p['x']-mx) else ("east" if p['x']>mx else "west")
                res[f"cad_{lbl}"] = p['v']
            return res
        except Exception as e: raise Exception(f"CAD Error: {e}")

    def run(self, files):
        out = {}
        # Vision MUST succeed or the whole card fails (Red X)
        if files.get('image'): 
            out.update(self.extract_vision(files['image']))
        
        # Others update if they exist
        if files.get('excel'): out.update(self.extract_excel(files['excel']))
        if files.get('zip'):   out.update(self.extract_gis(files['zip']))
        if files.get('dwg'):   out.update(self.extract_cad(files['dwg']))
        return out