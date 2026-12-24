import re
import subprocess

with open('考研史纲全景交互沙盘.html', 'r', encoding='utf-8') as f:
    html = f.read()

# Extract script content
scripts = re.findall(r'<script>([\s\S]*?)</script>', html)
print(f"Found {len(scripts)} script tags")

for idx, script in enumerate(scripts):
    # Mock window, document, api-shim
    mock_env = """
    const window = {
      addEventListener: (event, fn) => { if (event === 'DOMContentLoaded') setTimeout(fn, 10); },
      notebookAppApi: null
    };
    const document = {
      getElementById: (id) => ({
        textContent: '',
        innerHTML: '',
        style: {},
        classList: { add: ()=>{}, remove: ()=>{}, toggle: ()=>{} },
        setAttribute: ()=>{},
        removeAttribute: ()=>{},
        appendChild: ()=>{},
        querySelector: ()=>({ src: '', textContent: '', style: {} }),
        value: ''
      }),
      createElement: (tag) => ({
        className: '',
        innerHTML: '',
        style: {},
        classList: { add: ()=>{}, remove: ()=>{} },
        appendChild: ()=>{},
        onclick: null
      }),
      createElementNS: (ns, tag) => ({
        setAttribute: ()=>{},
        appendChild: ()=>{},
        style: {},
        classList: { add: ()=>{}, remove: ()=>{} },
        onclick: null
      }),
      body: {
        classList: { add: ()=>{}, remove: ()=>{}, toggle: ()=>{} }
      }
    };
    """
    test_code = mock_env + script
    with open('temp_test_script.js', 'w', encoding='utf-8') as sf:
        sf.write(test_code)

    try:
        res = subprocess.run(['node', 'temp_test_script.js'], capture_output=True, text=True, timeout=5)
        if res.returncode == 0:
            print(f"Script {idx} executed successfully without syntax error!")
        else:
            print(f"Script {idx} ERROR:\n{res.stderr}")
    except Exception as e:
        print(f"Script {idx} exception: {e}")

