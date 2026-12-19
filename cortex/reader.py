"""Local Markdown and KaTeX parsing. Native Qt layout, no browser or network."""
from functools import lru_cache
import html
import re
from xml.etree import ElementTree as ET

from PySide6.QtQml import QJSEngine, QJSValue
from .storage import ROOT


def rich_math(node):
    """Project MathML into the subset understood by QTextDocument."""
    tag = node.tag.split('}')[-1]
    if tag == 'annotation':
        return ''
    text = html.escape(node.text or '')
    children = [rich_math(child) for child in node]
    if tag in ('msub','munder','msup','mover','msubsup','munderover'):
        out = children[0]
        if tag in ('munder','msub','msubsup','munderover'):
            out += '<sub>'+children[1]+'</sub>'
        if tag in ('mover','msup','msubsup','munderover'):
            out += '<sup>'+children[-1]+'</sup>'
        return out
    if tag == 'mi':
        return '<i>'+text+'</i>' if len(text)==1 else text
    if tag == 'mo' and text in ('+','−','=','×','∈','∉','≠','→','&lt;','&gt;','≤','≥','⇒','⇔'):
        return ' '+text+' '
    if tag == 'mfrac':
        def group(expr):
            return expr if len(expr)==1 else '('+expr+')'
        return group(children[0])+'⁄'+group(children[1])
    if tag == 'msqrt':
        return '√('+''.join(children)+')'
    if tag == 'mroot':
        return '<sup>'+children[1]+'</sup>√('+children[0]+')'
    if tag == 'mspace':
        return ' '
    if tag == 'mtr':
        return '　'.join(children)
    if tag == 'mtable':
        return '<br>'.join(children)
    if tag == 'mstyle' and 'mathcolor' in node.attrib:
        return ''.join(children)
    if node.get('mathvariant')=='double-struck':
        text = text.translate(str.maketrans('RNZQC','ℝℕℤℚℂ'))
    return text+''.join(children)


class Reader:
    def __init__(self):
        self.js = QJSEngine()
        for asset in ('katex/katex.min.js','markdown-it.min.js'):
            path = ROOT/'studyqueues/studio_web/assets/vendor'/asset
            result = self.js.evaluate(path.read_text('utf8'),asset)
            if result.isError():
                raise RuntimeError(result.toString())
        self.markdown = self.js.evaluate("""(function(){
            var md=markdownit({html:false,linkify:false});
            md.renderer.rules.image=function(tokens,i){
                var src=tokens[i].attrGet('src');
                if(!/^data:image\\/(png|jpe?g|gif|webp);base64,[A-Za-z0-9+/=]+$/i.test(src))
                    return md.utils.escapeHtml(tokens[i].content);
                return '<img src="'+src+'" />';
            };
            return function(t){return md.render(t);};
        })()""")
        self.formula = self.js.evaluate("""(function(t,block){return katex.renderToString(t,{
                output:'mathml',displayMode:block,trust:false,strict:'ignore',maxExpand:500});})""")

    @lru_cache(maxsize=512)
    def math(self, text, block):
        result = self.formula.call([QJSValue(text),QJSValue(block)])
        if not result.isError():
            try:
                return '<span style="font-family:Cambria Math;color:#ffe4b2">'+rich_math(ET.fromstring(result.toString()))+'</span>'
            except (ET.ParseError,IndexError):
                pass
        return '<code>'+html.escape(text)+'</code>'

    @lru_cache(maxsize=12)
    def render(self, source):
        tokens = []
        def sub(m):
            raw = m.group(0)
            if raw.startswith(chr(96)):
                return raw
            block = raw.startswith('$$')
            size = 2 if block else 1
            index = len(tokens)
            tokens.append(self.math(raw[size:-size].strip(),block))
            marker = f'CXFORMULA{index}END'
            return '\n\n'+marker+'\n\n' if block else marker
        tagged = re.sub(r'\x60{3}[\s\S]*?\x60{3}|\x60[^\x60\n]+\x60|\$\$[\s\S]+?\$\$|(?<!\\)\$[^$\n]+?\$',sub,source)
        rendered = self.markdown.call([QJSValue(tagged)])
        if rendered.isError():
            return html.escape(source).replace('\n','<br>')
        result = re.sub(r'CXFORMULA(\d{1,5})END',
                        lambda m: tokens[int(m[1])] if int(m[1])<len(tokens) else m[0],rendered.toString())
        return '''<style>h1,h2,h3 {color:#84e7be;font-size:115%}
            pre,code {color:#ffcb88;font-family:Consolas}
            a {color:#84e7be} p {margin-top:8px;margin-bottom:12px}</style>'''+result
