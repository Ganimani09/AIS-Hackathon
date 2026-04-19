import zipfile
import xml.etree.ElementTree as ET
import sys

def extract_text_from_docx(docx_path):
    ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
    
    with zipfile.ZipFile(docx_path) as docx:
        content = docx.read('word/document.xml')
    
    tree = ET.fromstring(content)
    
    paragraphs = []
    for paragraph in tree.findall('.//w:p', namespaces=ns):
        texts = []
        for node in paragraph.findall('.//w:t', namespaces=ns):
            if node.text:
                texts.append(node.text)
        paragraphs.append(''.join(texts))
        
    return '\n'.join(paragraphs)

if __name__ == "__main__":
    # Use the Russian filename seen in the ls output
    # It might be tricky to match the exact bytes because of the encoding in the ls output
    # But I see 'Критерии защиты 3.0.docx' in the user prompt.
    text = extract_text_from_docx('Критерии защиты 3.0.docx')
    with open('docx_output_utf8.txt', 'w', encoding='utf-8') as f:
        f.write(text)
