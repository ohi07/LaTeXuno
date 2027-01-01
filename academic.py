# Copyright 2027 Abdur Rahman Ohi
# SPDX-License-Identifier: Apache-2.0
"""Original academic starters; not official publisher templates."""
from decimal import Decimal, InvalidOperation

POSTER_SIZES = {
    "a0": ("84.1", "118.9"), "a1": ("59.4", "84.1"), "a2": ("42", "59.4"),
    "a3": ("29.7", "42"), "36x48": ("91.44", "121.92"),
    "24x36": ("60.96", "91.44"), "16:9": ("50.625", "90"), "4:3": ("60", "80"),
}
TEMPLATES = ("course", "ieee", "acm", "springer", "elsevier", "dissertation", "poster", "slides")

def dimension(value):
    try:
        number = Decimal(str(value))
        if not number.is_finite() or not Decimal("20") <= number <= Decimal("150"):
            raise ValueError
        return number.quantize(Decimal("0.001"))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("Poster dimensions must be 20–150 cm.") from None

def poster_dimensions(size="a0", orientation="landscape", width=None, height=None):
    if orientation not in ("portrait", "landscape"):
        raise ValueError("Choose portrait or landscape.")
    if size == "custom":
        w, h = dimension(width), dimension(height)
        # Custom dimensions are explicit; do not silently rotate them.
        return w, h
    if size not in POSTER_SIZES:
        raise ValueError("Unknown poster size.")
    short, long = map(dimension, POSTER_SIZES[size])
    return (long, short) if orientation == "landscape" else (short, long)

def poster(size, orientation, width, height):
    w, h = poster_dimensions(size, orientation, width, height)
    columns = 3 if w >= h else 2
    return r"""% Original LaTeXuno research poster starter.
% Confirm the required physical dimensions with your event organizer.
\documentclass[12pt]{article}
\usepackage[paperwidth="""+str(w)+r"""cm,paperheight="""+str(h)+r"""cm,margin=2cm]{geometry}
\usepackage{graphicx,amsmath,xcolor,multicol,caption}
\pagestyle{empty}
\setlength{\columnsep}{2cm}
\setlength{\parindent}{0pt}
\definecolor{accent}{HTML}{145B70}
\newcommand{\posterheading}[1]{\par\vspace{1cm}{\color{accent}\bfseries\LARGE #1}\par\smallskip}
\begin{document}
\begin{center}
{\fontsize{52}{60}\selectfont\bfseries Research Poster Title\par}
\vspace{0.5cm}
{\fontsize{28}{34}\selectfont Author Name(s) --- Institution\par}
\vspace{1cm}
\end{center}
\fontsize{24}{30}\selectfont
\begin{multicols}{"""+str(columns)+r"""}
\posterheading{Background}
Explain the problem and why it matters.
\posterheading{Objectives}
State your research question.
\posterheading{Methodology}
Describe the data and experimental design.
\posterheading{Results}
Insert your charts and findings here. Use the figure importer for non-floating figures.
\posterheading{Discussion}
Interpret key findings, uncertainties and limitations.
\posterheading{Conclusion}
Summarize the contribution and next steps.
\posterheading{References}
Add references and acknowledgments.
\end{multicols}
\end{document}
"""

def template(name, size="a0", orientation="landscape", width=None, height=None, aspect="16:9"):
    if name == "course":
        return r"""% LaTeXuno course assignment / lab report starter.
% Replace every placeholder and follow your course instructions.
\documentclass[11pt,a4paper]{article}
\usepackage[margin=1in]{geometry}
\usepackage{graphicx,amsmath,booktabs}
\title{Assignment or Lab Report Title}
\author{Student Name \\ Student ID \\ Course Code and Course Title \\ Department / University}
\date{\today}
\begin{document}
\maketitle
\section{Objective}
State the assignment goal or research question.
% Add the instructor, section, and submission date if required by your course.
\section{Method}
Explain your approach and cite sources when applicable.
\section{Results}
Present your own observations and results.
\begin{table}[htbp]
\centering
\begin{tabular}{ll}
\hline
Metric & Result \\
\hline
Your metric & Your result \\
\hline
\end{tabular}
\caption{Replace this example with your actual results.}
\end{table}
% Use the figure importer to add an image here.
\section{Discussion}
Interpret the results and describe limitations.
\section{Conclusion}
Summarize what you learned.
% After adding real references and citations, uncomment:
% \bibliographystyle{plain}
% \bibliography{references}
\end{document}
"""
    if name == "poster":
        return poster(size, orientation, width, height)
    if name == "slides":
        if aspect not in ("16:9","4:3"):
            raise ValueError("Choose a 16:9 or 4:3 slide ratio.")
        ratio = "169" if aspect == "16:9" else "43"
        return r"""% Original LaTeXuno academic presentation starter.
\documentclass[aspectratio="""+ratio+r"""]{beamer}
\usepackage{graphicx}
\usetheme{default}
\title{Research Presentation}
\author{Author Name}
\institute{Institution}
\begin{document}
\begin{frame}
\titlepage
\end{frame}
\begin{frame}{Research problem}
Describe the motivation and research question.
\end{frame}
\begin{frame}{Methodology}
Describe the experimental design.
\end{frame}
\begin{frame}{Results}
Insert findings and figures.
\end{frame}
\begin{frame}{Conclusion}
Summarize findings and limitations.
\end{frame}
\end{document}
"""
    if name == "dissertation":
        return r"""% Original dissertation starter; check your university's formatting rules.
\documentclass[12pt,a4paper,oneside]{report}
\usepackage[margin=1in]{geometry}
\usepackage{graphicx,amsmath,setspace}
\onehalfspacing
\title{Dissertation Title}
\author{Author Name}
\begin{document}
\maketitle
\chapter*{Declaration}
Write your institution-specific declaration here.
\chapter*{Abstract}
Summarize your research.
\chapter*{Acknowledgments}
Thank contributors and supporters.
\tableofcontents
\listoffigures
\listoftables
\chapter{Introduction}
\chapter{Literature Review}
\chapter{Methodology}
\chapter{Results}
\chapter{Discussion}
\chapter{Conclusion and Future Work}
% Uncomment after adding citations and references.
% \bibliographystyle{plain}
% \bibliography{references}
\appendix
\chapter{Supplementary Material}
\end{document}
"""
    headers = {
      "ieee": (r"\documentclass[conference]{IEEEtran}", r"\title{Research Paper Title}"+"\n"+r"\author{\IEEEauthorblockN{Author Name}\IEEEauthorblockA{Institution}}", "IEEEtran"),
      "acm": (r"\documentclass[sigconf,nonacm]{acmart}", r"\title{Research Paper Title}"+"\n"+r"\author{Author Name}"+"\n"+r"\affiliation{\institution{Institution}\country{Country}}", "ACM-Reference-Format"),
      "springer": (r"\documentclass{llncs}", r"\title{Research Paper Title}"+"\n"+r"\author{Author Name}"+"\n"+r"\institute{Institution}", "splncs04"),
      "elsevier": (r"\documentclass[preprint,12pt]{elsarticle}", r"\begin{frontmatter}"+"\n"+r"\title{Research Paper Title}"+"\n"+r"\author{Author Name}"+"\n"+r"\begin{abstract}Summarize the research.\end{abstract}"+"\n"+r"\end{frontmatter}", "elsarticle-num"),
    }
    if name not in headers:
        raise ValueError("Unknown academic template.")
    cls, front, bib = headers[name]
    starter = "% Original LaTeXuno starter; not an official publisher submission template.\n% Check venue instructions and install the required document class.\n"
    abstract = r"\begin{abstract}Summarize the research.\end{abstract}"
    if name == "elsevier":
        start = "\\begin{document}\n"+front+"\n"
    elif name == "acm":
        start = front+"\n\\begin{document}\n"+abstract+"\n\\maketitle\n"
    else:
        start = front+"\n\\begin{document}\n\\maketitle\n"+abstract+"\n"
    sections = "\n".join("\\section{"+heading+"}\n% "+prompt+"\n" for heading,prompt in (
        ("Introduction","Describe the problem, research question, and contribution."),
        ("Related Work","Compare relevant cited research; avoid unsupported novelty claims."),
        ("Methodology","Describe data, experimental setup, and reproducibility details."),
        ("Results","Report measured outcomes with units and appropriate figures or tables."),
        ("Discussion","Discuss limitations, uncertainty, and implications."),
        ("Conclusion","Summarize findings and next steps.")))
    return starter+cls+"\n\\usepackage{graphicx,amsmath}\n"+start+sections+"\n% Uncomment after adding citations and references.\n% \\bibliographystyle{"+bib+"}\n% \\bibliography{references}\n\\end{document}\n"
