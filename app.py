bin/env python3
"""
Animated README Generator
Génère des GIFs animés depuis du contenu Markdown
"""

from flask import Flask, request, send_file, render_template_string
from playwright.sync_api import sync_playwright
from PIL import Image
import io
import base64
import hashlib
import os
from pathlib import Path

app = Flask(__name__)

# Configuration
CACHE_DIR = Path("/app/cache")
CACHE_DIR.mkdir(exist_ok=True)

# Templates HTML inline
HOME_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=800">
    <title>Animated README Generator</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border-radius: 20px;
            padding: 40px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
        }
        h1 {
            color: #667eea;
            margin-bottom: 10px;
            font-size: 2.5em;
        }
        .tagline {
            color: #666;
            margin-bottom: 30px;
            font-size: 1.1em;
        }
        .form-group {
            margin-bottom: 20px;
        }
        label {
            display: block;
            margin-bottom: 8px;
            font-weight: 600;
            color: #333;
        }
        textarea {
            width: 100%;
            min-height: 200px;
            padding: 15px;
            border: 2px solid #e0e0e0;
            border-radius: 10px;
            font-family: 'Courier New', monospace;
            font-size: 14px;
            resize: vertical;
            transition: border-color 0.3s;
        }
        textarea:focus {
            outline: none;
            border-color: #667eea;
        }
        .options {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 20px;
        }
        select {
            width: 100%;
            padding: 12px;
            border: 2px solid #e0e0e0;
            border-radius: 10px;
            font-size: 14px;
            background: white;
            cursor: pointer;
            transition: border-color 0.3s;
        }
        select:focus {
            outline: none;
            border-color: #667eea;
        }
        button {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            padding: 15px 40px;
            border-radius: 10px;
            font-size: 16px;
            font-weight: 600;
            cursor: pointer;
            transition: transform 0.2s;
            width: 100%;
        }
        button:hover {
            transform: translateY(-2px);
        }
        button:active {
            transform: translateY(0);
        }
        .result {
            margin-top: 30px;
            padding: 20px;
            background: #f8f9fa;
            border-radius: 10px;
            display: none;
        }
        .result.show {
            display: block;
        }
        .result h3 {
            margin-bottom: 15px;
            color: #667eea;
        }
        .markdown-code {
            background: #2d3748;
            color: #e2e8f0;
            padding: 15px;
            border-radius: 8px;
            font-family: 'Courier New', monospace;
            font-size: 14px;
            overflow-x: auto;
            margin-bottom: 15px;
        }
        .preview {
            text-align: center;
            padding: 20px;
            background: white;
            border-radius: 8px;
        }
        .preview img {
            max-width: 100%;
            border-radius: 8px;
            box-shadow: 0 4px 15px rgba(0,0,0,0.1);
        }
        .loading {
            display: none;
            text-align: center;
            padding: 20px;
        }
        .loading.show {
            display: block;
        }
        .spinner {
            border: 4px solid #f3f3f3;
            border-top: 4px solid #667eea;
            border-radius: 50%;
            width: 40px;
            height: 40px;
            animation: spin 1s linear infinite;
            margin: 0 auto;
        }
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🎨 Animated README Generator</h1>
        <p class="tagline">Transformez votre README en GIF animé pour GitHub</p>
        
        <form id="generatorForm">
            <div class="form-group">
                <label for="content">📝 Contenu Markdown</label>
                <textarea id="content" name="content" placeholder="# Mon Projet&#10;&#10;Description incroyable...&#10;&#10;## Features&#10;- Feature 1&#10;- Feature 2" required></textarea>
            </div>
            
            <div class="options">
                <div class="form-group">
                    <label for="color">🎨 Couleur de fond</label>
                    <select id="color" name="color">
                        <option value="#667eea">Bleu</option>
                        <option value="#27ae60">Vert</option>
                        <option value="#f39c12">Jaune</option>
                        <option value="#e74c3c">Rouge</option>
                        <option value="#9b59b6">Violet</option>
                        <option value="#34495e">Gris foncé</option>
                    </select>
                </div>
                
                <div class="form-group">
                    <label for="animation">✨ Animation</label>
                    <select id="animation" name="animation">
                        <option value="pulse">Pulse</option>
                        <option value="glow">Glow</option>
                        <option value="subtle">Subtle</option>
                        <option value="none">Aucune</option>
                    </select>
                </div>
            </div>
            
            <button type="submit">🚀 Générer le GIF</button>
        </form>
        
        <div class="loading" id="loading">
            <div class="spinner"></div>
            <p style="margin-top: 15px; color: #666;">Génération en cours...</p>
        </div>
        
        <div class="result" id="result">
            <h3>✅ GIF généré avec succès !</h3>
            
            <label><strong>Code Markdown à copier :</strong></label>
            <div class="markdown-code" id="markdownCode"></div>
            
            <label><strong>Aperçu :</strong></label>
            <div class="preview">
                <img id="previewImg" alt="Preview">
            </div>
        </div>
    </div>
    
    <script>
        const form = document.getElementById('generatorForm');
        const loading = document.getElementById('loading');
        const result = document.getElementById('result');
        
        form.addEventListener('submit', async (e) => {
            e.preventDefault();
            
            loading.classList.add('show');
            result.classList.remove('show');
            
            const formData = new FormData(form);
            const content = formData.get('content');
            const color = formData.get('color');
            const animation = formData.get('animation');
            
            const encoded = btoa(unescape(encodeURIComponent(content)));
            const url = `/render.gif?content=${encoded}&color=${encodeURIComponent(color)}&animation=${animation}`;
            
            // Attendre que l'image soit générée
            try {
                const response = await fetch(url);
                if (response.ok) {
                    document.getElementById('markdownCode').textContent = `![Animated README](${window.location.origin}${url})`;
                    document.getElementById('previewImg').src = url;
                    
                    loading.classList.remove('show');
                    result.classList.add('show');
                } else {
                    alert('Erreur lors de la génération');
                    loading.classList.remove('show');
                }
            } catch (error) {
                alert('Erreur : ' + error.message);
                loading.classList.remove('show');
            }
        });
    </script>
</body>
</html>
"""

RENDER_HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        body {{
            margin: 0;
            padding: 40px;
            background: {color};
            color: white;
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif;
            line-height: 1.6;
        }}
        .content {{
            max-width: 800px;
            animation: {animation} 2s ease-in-out infinite;
        }}
        h1 {{ font-size: 2.5em; margin-bottom: 0.5em; }}
        h2 {{ font-size: 2em; margin-top: 1em; margin-bottom: 0.5em; }}
        h3 {{ font-size: 1.5em; margin-top: 0.8em; }}
        p {{ margin-bottom: 1em; }}
        ul, ol {{ margin-left: 2em; margin-bottom: 1em; }}
        li {{ margin-bottom: 0.5em; }}
        code {{
            background: rgba(0,0,0,0.2);
            padding: 2px 6px;
            border-radius: 3px;
            font-family: 'Courier New', monospace;
        }}
        pre {{
            background: rgba(0,0,0,0.3);
            padding: 15px;
            border-radius: 5px;
            overflow-x: auto;
        }}
        
        @keyframes pulse {{
            0%, 100% {{ opacity: 1; }}
            50% {{ opacity: 0.8; }}
        }}
        
        @keyframes glow {{
            0%, 100% {{ filter: brightness(1); }}
            50% {{ filter: brightness(1.2); }}
        }}
        
        @keyframes subtle {{
            0%, 100% {{ transform: translateY(0); }}
            50% {{ transform: translateY(-5px); }}
        }}
    </style>
</head>
<body>
    <div class="content">
        {html_content}
    </div>
</body>
</html>
"""

def generate_cache_key(content_b64, color, animation):
    """Générer clé de cache unique"""
    data = f"{content_b64}{color}{animation}"
    return hashlib.md5(data.encode()).hexdigest()

def generate_gif(content_b64, color, animation):
    """Générer GIF animé avec Playwright"""
    try:
        # Décoder contenu
        content = base64.b64decode(content_b64).decode('utf-8')
        
        # Convertir Markdown en HTML (simple)
        import markdown
        html_content = markdown.markdown(content, extensions=['extra', 'codehilite'])
        
        # HTML complet
        html_full = RENDER_HTML_TEMPLATE.format(
            color=color,
            animation=animation,
            html_content=html_content
        )
        
        # Générer frames avec Playwright
        frames = []
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={'width': 800, 'height': 600})
            page.set_content(html_full)
            page.wait_for_timeout(500)  # Attendre rendu
            
            # Capturer 20 frames (animation de 2 secondes à 10fps)
            for i in range(20):
                screenshot = page.screenshot()
                img = Image.open(io.BytesIO(screenshot))
                frames.append(img)
                page.wait_for_timeout(100)  # 10fps
            
            browser.close()
        
        # Créer GIF
        gif_io = io.BytesIO()
        frames[0].save(
            gif_io,
            format='GIF',
            save_all=True,
            append_images=frames[1:],
            duration=100,  # 100ms par frame = 10fps
            loop=0,
            optimize=True
        )
        gif_io.seek(0)
        
        return gif_io
        
    except Exception as e:
        print(f"Erreur génération GIF: {e}")
        raise

@app.route('/')
def home():
    """Page d'accueil avec interface"""
    return render_template_string(HOME_TEMPLATE)

@app.route('/render.gif')
def render_gif():
    """Endpoint génération GIF"""
    try:
        content_b64 = request.args.get('content', '')
        color = request.args.get('color', '#667eea')
        animation = request.args.get('animation', 'pulse')
        
        if not content_b64:
            return "Missing content parameter", 400
        
        # Vérifier cache
        cache_key = generate_cache_key(content_b64, color, animation)
        cache_path = CACHE_DIR / f"{cache_key}.gif"
        
        if cache_path.exists():
            print(f"Cache hit: {cache_key}")
            return send_file(cache_path, mimetype='image/gif')
        
        # Générer GIF
        print(f"Generating: {cache_key}")
        gif_bytes = generate_gif(content_b64, color, animation)
        
        # Sauvegarder cache
        with open(cache_path, 'wb') as f:
            f.write(gif_bytes.getvalue())
        
        gif_bytes.seek(0)
        return send_file(gif_bytes, mimetype='image/gif')
        
    except Exception as e:
        print(f"Error: {e}")
        return str(e), 500

@app.route('/health')
def health():
    """Health check"""
    return {'status': 'healthy', 'cache_size': len(list(CACHE_DIR.glob('*.gif')))}

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
