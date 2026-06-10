# ==================== Imports ====================
from tkinter import END,WORD,Menu,filedialog,messagebox,INSERT,colorchooser,PhotoImage
from os import makedirs,path,removedirs,remove,walk,path as osPathSerial
from customtkinter import CTk,CTkButton,CTkFrame,CTkEntry,CTkLabel,CTkTextbox,CTkCheckBox,StringVar,CTkFont,CTkScrollableFrame
from json import dumps as json_dumps,loads as json_loads
from sys import argv as opWithFile
from fpdf import FPDF
import sys, os
from rapidfuzz.distance import Levenshtein
import unicodedata

def normalize_word(word):
    return unicodedata.normalize("NFC", word).casefold()

# python -m nuitka --onefile --show-progress --windows-console-mode=disable --plugin-enable=tk-inter --windows-icon-from-ico=imageres_19.ico TopNote.py --include-data-dir=Ressources=Ressources

# ==================== Variables ====================
autosave : bool = False
rememberTags : bool = True
saved : bool = True
font_size : int = 10
filepath : str = ""
checkingOrth : bool = False

openedWindows : list[CTk] = []

defaultSettings : dict[str,bool|int|str] = {
    'font-size':10,
    'auto-save':False,
    'delTabsUponStartUp':False,
    'remember-tags':True,
    'dictionnary':''
}

tags : dict[str,tuple] = {
    'underLine':(),
    'bold':(),
    'underLineBold':()
}

overLineTags : dict[str,str] = {}

dictionnary : set[str] = set()

# // Stores invalid words and their closest correction
corrections : dict[str,str] = {}

# ==================== Np--'s Files | Constants ====================
NPFILES : list[str] = [
    infoFile := "C:/Np--/info.txt",
    settingsFile := "C:/Np--/settings.txt",
    openedFile := "C:/Np--/opened_files.txt",
]

VERSION : str = '1.0'
KEY : str = '%VSpry%jhx?cyycvvs!tnuu'

POWERS = [0] + [i**i for i in range(1, 50)]

# ==================== Unused ====================
def encode(string : str):
    
    new = ''
    
    for letter in string:
        new += chr(divmod(4*(ord(letter)-97)+3,27)[1]+97)

    return new

def decode(string : str):
    
    new = ''
    
    for letter in string:
        new += chr(divmod(7*(ord(letter)-97)+6,27)[1]+97)

    return new

# ==================== Utility functions ====================
def resource_path(rel_path: str) -> str:
    
    """
    Get absolute path to resource, works for dev and for Nuitka
    """
    
    base = (
        os.path.dirname(sys.executable)
        if getattr(sys, "frozen", False)
        else os.path.dirname(__file__)
    )
    return os.path.join(base, rel_path)

def exportToPdf() -> None:
    
    """
    Export the text with its tags to a pdf file using FPDF
    
    Thanks Claude :)
    """
    
    pdf = FPDF()
    pdf.add_page()

    font_path_regular = resource_path("Ressources/Fonts/DejaVuSansCondensed.ttf")
    font_path_bold = resource_path("Ressources/Fonts/DejaVuSansCondensed-Bold.ttf")

    pdf.add_font("DejaVu", "", font_path_regular)
    pdf.add_font("DejaVu", "B", font_path_bold)

    pdf.set_font("DejaVu", size=12)

    # ==================== Récupère tous les segments avec leurs tags ====================
    full_text = text.get("1.0", "end-1c")
    length = len(full_text)

    # // Pour chaque caractère, on note ses tags
    def get_tags_at(index):
        tags_here = text._textbox.tag_names(index)
        return set(tags_here)

    # // On découpe le texte en segments consécutifs ayant les mêmes tags
    segments = []
    i = 0
    while i < length:
        tk_index = f"1.0 + {i} chars"
        current_tags = get_tags_at(tk_index)
        j = i + 1
        while j < length:
            next_tags = get_tags_at(f"1.0 + {j} chars")
            if next_tags != current_tags:
                break
            j += 1
        segments.append((full_text[i:j], current_tags))
        i = j

    # ==================== Écrit chaque segment avec le bon style ====================
    pdf.set_left_margin(10)
    pdf.set_right_margin(10)
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.set_xy(10, 10)

    for segment_text, segment_tags in segments:

        is_bold = 'bold' in segment_tags or 'underLineBold' in segment_tags
        is_underline = 'underLine' in segment_tags or 'underLineBold' in segment_tags

        highlight_color = None
        for tag_name, color in overLineTags.items():
            # // Si le tag est dans le dictionnaire des tags de surlignage, on prend sa couleur
            if tag_name in segment_tags:
                highlight_color = color
                break

        style = ""
        if is_bold:
            style += "B"
        if is_underline:
            style += "U"

        pdf.set_font("DejaVu", style=style, size=12)

        if highlight_color:
            r = int(highlight_color[1:3], 16)
            g = int(highlight_color[3:5], 16)
            b = int(highlight_color[5:7], 16)
            pdf.set_fill_color(r, g, b)
            pdf.set_text_color(0, 0, 0)
        else:
            pdf.set_fill_color(255, 255, 255)
            pdf.set_text_color(0, 0, 0)

        # Gère les sauts de ligne manuellement
        lines = segment_text.split('\n')
        for k, line in enumerate(lines):
            if line:
                if highlight_color:
                    text_width = pdf.get_string_width(line) + pdf.c_margin * 2
                    x = pdf.get_x()
                    y = pdf.get_y()
                    
                    r = int(highlight_color[1:3], 16)
                    g = int(highlight_color[3:5], 16)
                    b = int(highlight_color[5:7], 16)
                    pdf.set_fill_color(r, g, b)
                    pdf.rect(x, y, text_width, 8, style="F")
                    
                    pdf.set_xy(x, y)
                
                pdf.write(8, line)
            
            if k < len(lines) - 1:
                pdf.ln(8)
    

    output = filedialog.asksaveasfilename(
        defaultextension=".pdf",
        filetypes=[("PDF", "*.pdf")],
        initialfile="document.pdf"
    )

    if output:
        pdf.output(output)

    return output


def saveTags():
    
    """
    Save tags to a file so that they can be used upon reopening (specificly for .txt files)
    """
    
    global tags,overLineTags
    
    tags['underLine'] = deserializeTagText(text.tag_ranges('underLine'))
    tags['bold'] = deserializeTagText(text.tag_ranges('bold'))
    tags['underLineBold'] = deserializeTagText(text.tag_ranges('underLineBold'))
    
    for name,color in overLineTags.items():
        
        desirializedText = deserializeTagText(text.tag_ranges(name))
        
        if desirializedText:
            tags[color] = deserializeTagText(text.tag_ranges(name))
    
    if any(list(tags.values())):
        slashAmount = hex(filepath.count('/')).replace('0x','')# if filepath.count('/') < 15 else 'f'
        
        with open(f'C:/Np--/tags/{filepath.replace('/','')[2:]}{slashAmount}.vsnote','w') as file:
            file.write(f'{len(text.get("1.0", "end-1c"))}|{json_dumps(tags).replace(' ','')}')


def saveVtxtTags():
    
    """
    Save tags to a file so that they can be used upon reopening (specificly for .vtxt files)
    """
    
    global tags,overLineTags
    
    tags['underLine'] = deserializeTagText(text.tag_ranges('underLine'))
    tags['bold'] = deserializeTagText(text.tag_ranges('bold'))
    tags['underLineBold'] = deserializeTagText(text.tag_ranges('underLineBold'))
    
    for name,color in overLineTags.items():
        tags[color] = deserializeTagText(text.tag_ranges(name))
    
    finalText = f'{json_dumps(tags)}{KEY}{text.get("1.0", "end-1c")}'
    
    with open(filepath,"w",encoding='utf-8') as f:
        f.write(finalText)


def checkPath(path : str) -> bool:
    
    """
    Checks if given file exists
    
    Returns True if path exists, else False
    """
    
    try:
        with open(path,"r",encoding='utf-8'):
            return True
    except:
        return False

 
def safeCloseWindow(selectedWindow : CTk,main : bool = False) -> None:
    
    """
    Closes the given window and removes it from the 'openedWindows' list
    
    Use the 'main' if the main window is closed
    """
    
    global openedWindows,saved
    
    if main:
        
        if not saved:
            awnser =  messagebox.askyesnocancel(title="Voulez-vous sauvegarder ?",message=f"Ce fichier n'a pas été sauvegardé, voulez vous le sauvegarder ?")
        else:
            awnser = ''
        
        if awnser == None:
            return
        
        elif awnser == True:
            save()
        
        selectedWindow.after(0, selectedWindow.destroy)
        
        for win in openedWindows:
            win.after(0, win.destroy)
            
        return
    
    else:
        selectedWindow.after(0, selectedWindow.destroy)
        openedWindows.remove(selectedWindow)
        
        
def addFileToTabs() -> None:
    
    """
    Adds the current filepath to the 'openedFile' file to list in the tab page
    """
    
    global filepath
    
    with open(openedFile,"r+",encoding='utf-8') as opened:
        files = opened.read()
        if not filepath in files:
            opened.write(f"\n{files}\n{filepath}")
            

def saveCurrPath() -> None:
    
    """
    Saves the current filepath so it can be remembered upon startups
    """
    
    global filepath
    
    with open(infoFile,"w+",encoding='utf-8') as info:
        info.write(filepath)

        
# ==================== Dict functions ====================
def replaceWord(new_word : str) -> None:
    
    """
    Replaces the selected word by the new word given in parameter (for corrections)
    """
    
    text.delete('sel.first','sel.last')
    text.insert(text.index(INSERT),new_word)

def loadDictionnary():
    
    """
    Gets a dictionnary file from the user
    """
    
    global dictionnary
    
    chosenDict = filedialog.askopenfilename()
    
    # // si aucun fichier n'a été sélectionné
    if not (chosenDict or checkPath(chosenDict)):
        return
    
    with open(chosenDict, "r", encoding="utf-8") as newDict:
        dictionnary = {
            normalize_word(word.strip())
            for word in newDict
        }
    
    changeSetting('dictionnary',chosenDict)


def checkOrth():
    
    """
    Check ortograph using the dictionnary
    """
    
    global dictionnary,defaultSettings
    
    text.tag_remove("F_HIGH2", "1.0", END)
    
    if not dictionnary:
        
        if defaultSettings.get('dictionnary'):
            
            with open(defaultSettings["dictionnary"], "r", encoding="utf-8") as newDict:
                dictionnary = {
                    normalize_word(word.strip())
                    for word in newDict
                }
            
        else:
            
            if messagebox.askquestion(title='Aucun dictionnaire trouvé !',message="Voulez vous choisir un dictionnaire ?") == 'yes':
                loadDictionnary()
            else:
                return
    
    invalid_words = []
    current_index = 1.0
    
    # // Set containing text that validates the word if it is present in it
    validParts = frozenset(('https://','www.'))
    
    for word in text.get(1.0,END).replace("'",' ').split():
        
        initial_word = word
        
        word = ''.join([letter for letter in word if letter.isalpha()])
        
        # // si le mot est de longueur 1 ou 0
        if len(word) < 2:
            continue
        
        # // si la premiere lettre est une majuscule (nom propre)
        elif word[0].isupper():
            continue
        
        # // si le mot est entre guillemets
        elif word[0] == word[-1] == '"':
            continue
        
        elif any(v in initial_word for v in validParts):
            continue
        
        if not word.casefold() in dictionnary:
            
            # // gets the index of the word
            found = text.search(initial_word,current_index)
            
            invalid_words.append((initial_word,found))
            
            current_index = found
    
    
    text.tag_config("F_HIGH2",background="red")
    
    text.configure(state='disabled')
    
    for word,index in invalid_words:
        corrections[word] = ''
        second_index = index.split('.')[0] + '.' +str(int(index.split('.')[1]) + len(word))
        
        text.tag_add('F_HIGH2',index,second_index)
        
    text.configure(state='normal')
        

def delFHIGH():
    
    """
    Removes the F_HIGH2 tag used by 'checkOrth'
    """
    
    text.tag_remove("F_HIGH2",1.0,END)
    

def addWordToDictionnary():
    
    """
    Adds a word to the dictionnary used for orthograph checking
    """
    
    global dictionnary
    
    try:
        newWord = text.get('sel.first','sel.last')
    except:
        newWord = None
        return
        
    newWord = ''.join([letter for letter in newWord if letter.isalpha()])
    
    if newWord:
        # // on rajoute le mot au dictionnaire
        with open(defaultSettings['dictionnary'],'a',encoding='utf-8') as file:
            file.write(f'\n{newWord}')
        
        # // on actualise le dictionnaire
        with open(defaultSettings['dictionnary'],'r',encoding='utf-8') as file:
            dictionnary = set([word.replace('\n','') for word in file.readlines()])
            
    if text.tag_ranges('F_HIGH2'):
        delFHIGH()
        checkOrth()
        
        
def removeWordFromDictionnary():
    
    """
    Removes a word from the dictionnary used for orthograph checking
    """
    
    global dictionnary
    
    try:
        wordToRemove = text.get('sel.first','sel.last')
    except:
        wordToRemove = None
        return
        
    wordToRemove = ''.join([letter for letter in wordToRemove if letter.isalpha()])
    
    if wordToRemove:
        # // on lit le dictionnaire
        with open(defaultSettings['dictionnary'],'r',encoding='utf-8') as file:
            dictWords = file.read()
        
        dictWords = dictWords.replace(f'\n{wordToRemove}','')
        dictWords = dictWords.replace(f'{wordToRemove}\n','')
        
        # // on réécrit le dictionnaire sans le mot à supprimer
        with open(defaultSettings['dictionnary'],'w',encoding='utf-8') as file:
            file.write(dictWords)
        
        # // on actualise le dictionnaire
        with open(defaultSettings['dictionnary'],'r',encoding='utf-8') as file:
            dictionnary = set([word.replace('\n','') for word in file.readlines()])
            
    if text.tag_ranges('F_HIGH2'):
        delFHIGH()
        checkOrth()
        
        
def getClosestWord(given_word : str,given_dir : set) -> str:
    
    """
    Gets the closest word to the given word in the dictionnary :o
    """
    
    correct = []
    
    # // Cleans the word
    given_word = ''.join(c for c in given_word if c.isalpha())
    if not given_word or not given_dir:
        return correct
    
    letters = set(given_word)
    let_lenght = len(letters) / 1.5
    
    given_word_len = len(given_word)
    given_word_first,given_word_last = given_word[0],given_word[-1]
    
    # // Remove words way longer or shorter than the given word --- Remove words that are too different from the given word --- Remove words that do not start or end with the same letter as the given word
    given_dir = {word for word in given_dir if (abs(len(word) - given_word_len) < 2) and (word[0] == given_word_first or word[-1] == given_word_last) and (len(set(word) & letters) > let_lenght)}
    
    try:
        correct.append(min(given_dir, key=lambda w: Levenshtein.distance(given_word, w)))
        given_dir.remove(correct[0])
    except:pass
    
    
    wordRank = {}
    
    for word in given_dir:

        chainAmountPoints = 0
        currentChain = []
        
        for letter in word:
            
            currentChain.append(letter)
            
            if not ''.join(currentChain) in given_word:
                chainAmountPoints += POWERS[len(currentChain)-1]
                currentChain = []
        
        if currentChain:
            chainAmountPoints += POWERS[len(currentChain)]
            
        wordRank[word] = (chainAmountPoints / len(word))
    
    try:
        correct.append(max(wordRank, key=wordRank.get))
    except:pass
    
    return correct

# ==================== Tag scripts ====================
def findAndApplyTags(tag : str = '') -> None:
    
    """
    Finds the tag file and uses it to apply the tags
    """
    
    global filepath
    
    # // Si on donne des tags il les applique
    if tag:
        applyTags(tag)
        return
    
    # // Sinon il va les chercher
    filepath = filepath.replace('\\','/')
    
    # // Ancien type de fichiers
    tagPath = f'C:/Np--/tags/{filepath.split('/')[-1]}{hex(filepath.count('/')).replace('0x','')}.vsnote'
    
    # // Nouveau type de fichier
    # // Si on trouve un ancien type de fichier, on l'utilise, sinon on cherche le nouveu type de fichier
    if not checkPath(tagPath):
        tagPath = f'C:/Np--/tags/{filepath.replace('/','')[2:]}{hex(filepath.count('/')).replace('0x','')}.vsnote'
        
    if checkPath(tagPath) and checkPath(f'C:/Np--/tags/{filepath.replace('/','')[2:]}{hex(filepath.count('/')).replace('0x','')}.vsnote'):
        tagPath = f'C:/Np--/tags/{filepath.replace('/','')[2:]}{hex(filepath.count('/')).replace('0x','')}.vsnote'

    if checkPath(tagPath):
        with open(tagPath,'r') as file:
            info : list[str,str] = file.read().split('|')
        
        if 10 > len(text.get("1.0", "end-1c")) - int(info[0]) > -10:
            try:
                applyTags(json_loads(info[1]))
            except:
                pass
        else:
            pass

def changeTextStyle(font : str) -> None:
    
    """
    Possible values for 'font':
    - 'bold'
    - 'underLine'
    - 'underLineBold'
    - 'overLine'
    - 'remove-sel'
    - 'remove-all'
    """
    
    global saved,overLineTags
    
    saved = False
    
    update()
    
    last = 'sel.last'
    first = 'sel.first'
    
    # // Si on surligne une partie du texte
    if font == 'overLine':
        
        alreadyUsedColors = [v for k,v in overLineTags.items()]
        
        color = colorchooser.askcolor()[1]
        
        # // si la couleur a déja été utilisée, on partage le nom du tag
        if color in alreadyUsedColors:
            
            inverted = {v:k for k,v in overLineTags.items()}
            
            colorName = inverted[color]
            
            overLineTags[colorName] = color
            text.tag_add(colorName,first,last)
        
        # // Sinon, on crée un nouveau tag
        else:
            current_col_amount = str(len(overLineTags) + 1)
            text.tag_config(current_col_amount,background=color)
            overLineTags[current_col_amount] = color
            text.tag_add(current_col_amount,first,last)
    
    # // Suppression des tags de la selection
    if font == 'remove-sel':
        text._textbox.tag_remove('underLine',first,last)
        text._textbox.tag_remove('bold',first,last)
        text._textbox.tag_remove('underLineBold',first,last)
        
        for name,color in overLineTags.items():
            text.tag_remove(name,first,last)
        
        return
    
    # // Suppression de tous les tags
    elif font == 'remove-all':
        text._textbox.tag_remove('underLine',1.0,END)
        text._textbox.tag_remove('bold',1.0,END)
        text._textbox.tag_remove('underLineBold',1.0,END)
        
        for name,color in overLineTags.items():
            text.tag_remove(name,1.0,END)
            
        overLineTags = {}

        return
    
    global font_size
    
    bold_font = CTkFont(family="Arial", size= font_size + 5, weight="bold")
    text._textbox.tag_configure("bold", font=bold_font)
    
    underLine = CTkFont(family="Arial", size=font_size + 4,underline=True)
    text._textbox.tag_configure("underLine" ,font=underLine)
    
    underLineBold = CTkFont(family="Arial", size=font_size + 4,underline=True, weight="bold")
    text._textbox.tag_configure("underLineBold" ,font=underLineBold)

    try:
        if not text.get(first,last).replace('\n',''):
            return 0
        # // if the font or 'underLineBold' is already present in the selection
        if text._textbox.tag_nextrange(font,first, last) or text._textbox.tag_nextrange('underLineBold',first,last):
            
            if text._textbox.tag_nextrange('underLineBold',first,last):
                
                text._textbox.tag_remove('underLineBold',first,last)
                
                if font == 'bold':
                    text._textbox.tag_add("underLine", first,last)
                    text._textbox.tag_remove('bold',first,last)
                else:
                    text._textbox.tag_add("bold", first,last)
                    text._textbox.tag_remove('underLine',first,last)
                    
            else:
                text._textbox.tag_remove(font,first,last)
        
        # // if an other font is already present in the selection
        else:
            if text._textbox.tag_nextrange('bold',first,last) or text._textbox.tag_nextrange('underLine',first,last):
                text._textbox.tag_add("underLineBold", first,last)
            else:
                text._textbox.tag_add(font,first,last)
    except:
        pass

def updateFonts() -> None:
    
    """
    Change the fonts' sizes when 'font-size is changed'
    """

    bold_font = CTkFont(family="Arial", size= font_size + 5, weight="bold")
    text._textbox.tag_configure("bold", font=bold_font)
    
    underLine = CTkFont(family="Arial", size=font_size + 5,underline=True)
    text._textbox.tag_configure("underLine" ,font=underLine)
    
    underLineBold = CTkFont(family="Arial", size=font_size + 5,underline=True, weight="bold")
    text._textbox.tag_configure("underLineBold" ,font=underLineBold)

def deserializeTagText(tagsS : tuple[object]) -> tuple[tuple,...]:
    
    """
    Trasnforms (<string object: '4.0'>, <string object: '4.18'>, <string object: '39.0'>, <string object: '39.7'>)
    Into [('6.0', '6.62'), ('16.0', '16.49'), ('28.0', '28.57')]
    """
    
    theListOfAllTheTags : list = [str(i) for i in tagsS]
    
    newList = []
    
    for i in range(0,len(theListOfAllTheTags),2):
        newList.append((theListOfAllTheTags[i],theListOfAllTheTags[i+1]))
    
    return tuple(newList)

def applyTags(tagDict : dict) -> None:
    
    """
    Applies all the tags to the text.
    
    tagDict format : font-name:[[index1,index2],...]
    """
    
    global font_size,overLineTags
    
    bold_font = CTkFont(family="Arial", size= font_size + 5, weight="bold")
    text._textbox.tag_configure("bold", font=bold_font)
    
    underLine = CTkFont(family="Arial", size=font_size + 5,underline=True)
    text._textbox.tag_configure("underLine" ,font=underLine)
    
    underLineBold = CTkFont(family="Arial", size=font_size + 5,underline=True, weight="bold")
    text._textbox.tag_configure("underLineBold" ,font=underLineBold)
    
    count = 0
    
    for font,indexList in tagDict.items():
        
        if font in {'bold','underLine','underLineBold'}:
            
            for indexes in indexList:
                text._textbox.tag_add(font,str(indexes[0]),str(indexes[1]))
                
        else:
            
            for indexes in indexList:
                
                text.tag_config(str(count),background=font)
                text.tag_add(str(count),str(indexes[0]),str(indexes[1]))
                
                overLineTags[str(count)] = font
                
            count += 1

# ==================== File Menu functions ====================
def openfile() -> None:

    """
    Opens file with file dialog
    """

    global filepath,saved
    
    fileToOpen = filedialog.askopenfilename(title="Ouvrir un fichier",filetypes=[("Fichiers texte",["*.txt","*.vtxt"]),("Fichiers python","*.py"),("Fichiers Javascript","*.js"),("Autres fichiers","*.*")])
    
    if fileToOpen:
        
        filepath = fileToOpen

        text.delete("1.0",END)
        
        if not checkPath(filepath):
            messagebox.showinfo(title="Erreur de fichier",message=f"Ce fichier n'existe pas")

        with open(filepath,"r",encoding='utf-8') as file:
            try:
                text.insert("1.0",file.read())
            except UnicodeDecodeError:
                messagebox.showerror("Le fichier n'a pas pu être ouvert","Ce type de fichier ne peut pas être ouvert par TopNote")
                return 0

        saveCurrPath()

        # // if openedFile does not exist, we create it (Tabs)
        if not checkPath(openedFile):
            open(openedFile,"w",encoding='utf-8').close()

        addFileToTabs()
                
        saved = True

    window.title(f"TopNote V{VERSION} -- {filepath}")
    findAndApplyTags()
    
    update()
    saved = True
    
    text.focus()


def deleteFile() -> None:
    
    """
    Deletes the current opened file
    """
    
    global filepath
    
    if messagebox.askquestion(title="Voulez-vous supprimer le fichier ?",message=f"Etes vous sûr de voiloir supprimer le fichier ?") == 'yes':
        
        try:
            remove(filepath)
            filepath = ''
        except:
            pass
        
        finally:
        
            update()
            window.title(f"TopNote V{VERSION}")
            
            saveCurrPath()


def reloadFile():
    text.delete(1.0,END)
    init()


def renameFile() -> None:
    
    """
    Opens a file dialog to rename / change the location of the file
    """
    
    global filepath
    
    fileToSave = filedialog.asksaveasfile(initialfile=filepath,filetypes=[("Fichiers texte","*.txt"),("Fichiers vtexte",'*.vtxt'),("Fichiers python","*.py"),("Fichiers Javascript","*.js"),("Autres fichiers","*.*")])
    
    with open(filepath,'r',encoding='utf-8') as file:
        fText = file.read()
        
    if fileToSave:
        
        # // On supprime le fichier déja ouvert
        if checkPath(filepath):
            remove(filepath)
        
        filepath = fileToSave.name
        
        # // on écrit le nouveu fichier
        with open(filepath,'w',encoding='utf-8') as file:
            file.write(fText)
            
        update()
        window.title(f"TopNote V{VERSION} -- {filepath}")
        
        saveCurrPath()


def savefile() -> None:

    """
    __Uses filedialog to create a new file / overwrite a file__
    """

    global filepath,saved
    
    fileToSave = filedialog.asksaveasfile(defaultextension=".txt",filetypes=[("Fichiers texte","*.txt"),("Fichiers vtexte",'*.vtxt'),("Fichiers python","*.py"),("Fichiers Javascript","*.js"),("Autres fichiers","*.*")])
    
    if fileToSave:
        
        filepath = fileToSave.name
        
        # // Si on ouvre un fichier vtxt
        if filepath.endswith('.vtxt'):
            saveVtxtTags()
        # // Sinon
        else:
        
            with open(filepath,"w",encoding='utf-8') as f:
                f.write(text.get("1.0", "end-1c"))
            
        saveCurrPath()

        saved = True
                
        if rememberTags:
            saveTags()


def newFileWindow() -> None:
    
    """
    Creates a new file
    
    If the file si not saved, it asks to save it
    """

    global filepath,saved
    
    if not saved and messagebox.askquestion(title="Voulez-vous sauvegarder ?",message=f"Ce fichier n'a pas été sauvegardé, voulez vous le sauvegarder ?") == 'yes':
        save()

    filepath = ""
    window.title(f"TopNote V{VERSION}")
    text.delete(1.0,END)
    
    update()
    text.focus()
    
def save(event : int = 0) -> None:
    
    """
    Saves a file
    
    - If already in a file -> saves to this file
    - Else uses savefile() to create a new file
    """
    
    global rememberTags,tags,saved,overLineTags
    
    saved = True
    
    if filepath == "":
        savefile()
    else:
        
        if filepath.endswith('.vtxt'):
            saveVtxtTags()
        
        else:
        
            with open(filepath, "w", encoding="utf-8") as file:
                file.write(text.get("1.0", "end-1c"))

        
        if rememberTags:
            saveTags()
                
        saveCurrPath()
    
    if filepath:    
        window.title(f"TopNote V{VERSION} -- {filepath}")
        update()
    else:
        saved = False

# ==================== Right click functions ====================
def rightClickPopUp(event) -> None:
    
    """
    Spawns the small right click menu
    """
    
    # // We get the selected text
    try:
        selectedText = text.get('sel.first','sel.last')
    except:
        selectedText = None
    
    try:
        rightClickMenu.delete(7,END)
    except:
        pass
    
    # // We add corrections to the right click menu if there are some
    if type(corrections.get(selectedText)) == str:
        
        if corrections[selectedText]:
            corr = set(corrections[selectedText])
            
        else:
            corr = getClosestWord(selectedText,dictionnary)
        
        rightClickMenu.add_separator()
        
        for c in corr:
            rightClickMenu.add_command(label=f"Suggestion : {c}",command=lambda k=c: replaceWord(k))

        rightClickMenu.add_radiobutton(label="Ajouter au dictionnaire",command=addWordToDictionnary)
    
    # // Spawn the menu
    try:
        rightClickMenu.tk_popup(event.x_root, event.y_root)
    finally:
        rightClickMenu.grab_release()
        
def rightEvents(option : str) -> None:
    
    """
    Executes the event when right click
    
    Options:
    
    - 'cut'
    - 'copy'
    - 'paste'
    """
    
    last = 'sel.last'
    first = 'sel.first'

    try:
        selText = text.get(first,last)
    except:
        selText = None
    
    def copy():
        window.clipboard_clear()
        window.clipboard_append(selText)
    
    def removeText():
        if selText:
            text.delete(first,last)
    
    def paste():
        text.insert(text.index(INSERT),window.clipboard_get())
        
        if selText:
            removeText()
        
    if option == 'cut':
        copy()
        removeText()
    elif option == 'copy':
        copy()
    elif option == 'paste':
        paste()

# ==================== Other functions ====================

def changeSetting(varName,varValue) -> None:
    
    """
    Changes a given setting to a given value
    
    font-size : int
    auto-save : bool
    delTabsUponStartUp : bool
    dictionnary : str
    
    Raises an error if the given value does not exist
    """
    
    global defaultSettings
    
    # // intentionally throws an error if the name does not exist
    defaultSettings[varName]
    
    defaultSettings[varName] = varValue

    text.configure(font=("Arial",defaultSettings["font-size"]))
    font_label.configure(text=f"Font size : {defaultSettings["font-size"]}")
    autoSave_label.configure(text=f"Autosave : {defaultSettings["auto-save"]}")
    
    settings = json_dumps(defaultSettings)
        
    with open(settingsFile,'w',encoding='utf-8') as file:
        file.write(settings)


def initSettings() -> None:
    
    """
    Initializes all the variables with the settings file
    """
    
    def changeVariables() -> None:
        
        """
        Changes all the variables to the ones in the settings file
        """
        
        global font_size,delTabsUponStartUp,autosave,TkdelTabsUponStartUp,rememberTags,TkrememberTags,dictionnary
    
        font_size = defaultSettings['font-size']
        delTabsUponStartUp = defaultSettings["delTabsUponStartUp"]
        autosave = defaultSettings["auto-save"]
        rememberTags = defaultSettings['remember-tags']
        
        try:
            with open(defaultSettings["dictionnary"],'r',encoding='utf-8') as file:
                dictionnary = json_loads(file.read())
        except:
            dictionnary = ''
        
        if delTabsUponStartUp:
            TkdelTabsUponStartUp = StringVar(value="True")
        else:
            TkdelTabsUponStartUp = StringVar(value="False")

        if rememberTags:
            TkrememberTags = StringVar(value="True")
        else:
            TkrememberTags = StringVar(value="False")
        
        text.configure(font=("Arial",font_size))
        font_label.configure(text=f"Taille de la police : {font_size}")
        autoSave_label.configure(text=f"Sauvegarde automatique : {'oui' if autosave else 'non'}")


    global defaultSettings
    
    if not checkPath(settingsFile):
        with open(settingsFile,'w',encoding='utf-8') as file:
            file.write(json_dumps(defaultSettings))
        
        changeVariables()
        return None
    
    with open(settingsFile,"r",encoding='utf-8') as file:
        settings = file.read()
        
    try:
        settings : dict[str:bool|int|str] = json_loads(settings)
        
        if type(settings) == str:
            raise(IndentationError)
    
    # // if the parameters are invalid 
    except:
        settings = json_dumps(defaultSettings)
        
        with open(settingsFile,'w',encoding='utf-8') as file:
            file.write(settings)
        
        changeVariables()
        return None
    
    # // Les paramètres qui sont dans default settings mais pas dans le fichier setting
    notYetDefinedSetting = {settingName:settingValue
                            for settingName,settingValue in defaultSettings.items()
                            if not settingName in settings}
    
    defaultSettings = {settingName:settingValue
                       for settingName,settingValue in settings.items()
                       if settingName in defaultSettings}
    
    for settingName,settingValue in notYetDefinedSetting.items():
        defaultSettings[settingName] = settingValue
    
    changeVariables()


def init() -> None:

    """
    - Creates all the files needed for the app to run (opened files and last filepath)
    - Detect if we open a file with
    - Does everything that needs to be done before launch
    """
    
    global filepath,font_size,autosave,delTabsUponStartUp,TkdelTabsUponStartUp,Tkremembertags,saved
    
    if not path.exists("C:/Np--"):
        makedirs("C:/Np--") # // on crée le dossier s'il n'existe pas
        
    if not path.exists("C:/Np--/tags"):
        makedirs("C:/Np--/tags")
    
    if not checkPath(infoFile):
       open(infoFile,"w").close()
    
    with open(infoFile,"r",encoding='utf-8') as f:
        filepath = f.read()

    if not checkPath(openedFile):
        opened_files = open(openedFile,"w")
        opened_files.close()
    
    
    initSettings()
       

    if delTabsUponStartUp:
        with open(openedFile,"w"):
            pass
    
    # ================== Si on ouvre un fiuchier avec Np-- ==================
    if len(opWithFile) > 1:
        
        # // Modifie le chemin pour que le script puisse l'ouvrir
        given_file_path = " ".join(opWithFile[1:])
        given_file_path = given_file_path.strip('"')
        given_file_path = osPathSerial.abspath(given_file_path)

        # // Verify the file actually exists before trying to read it
        if checkPath(given_file_path):
            try:
                
                if given_file_path.endswith('.vtxt'):
                    
                    with open(given_file_path, 'r', encoding='utf-8') as file:
                        content = file.read()
                        
                    content = content.split(KEY)
                    
                    contentTags = json_loads(content[0])
                    contentText = content[1]
                    
                    text.insert(1.0,contentText)
                    findAndApplyTags(contentTags)
                    
                else:
                
                    with open(given_file_path, 'r', encoding='utf-8') as file:
                        content = file.read()
                        text.insert(1.0,content)
                        
                filepath = given_file_path
                        
                window.title(f"TopNote V{VERSION} -- {filepath}")


                findAndApplyTags()
                update()
                addFileToTabs()
                    
            except Exception as e:
                messagebox.showerror("Le fichier n'a pas pu être ouvert","Ce type de fichier ne peut pas être ouvert par TopNote")
                print(f"Error reading file: {e}")
                
            finally:
                saved = True
                savedLabel.configure(text=f"Sauvegarde : {'oui' if saved else 'non'}")
                
                addFileToTabs()
                saveCurrPath()
            
            saved = True
            savedLabel.configure(text=f"Sauvegarde : {'oui' if saved else 'non'}")
            
            return

    
    # // Si on n'a pas ouvert de fichier en particulier
    try:
            
        if filepath.endswith('.vtxt'):
                    
            with open(filepath, 'r', encoding='utf-8') as file:
                content = file.read()
                
            content = content.split(KEY)
            
            contentTags = json_loads(content[0])
            contentText = content[1]
            
            text.insert(1.0,contentText)
            findAndApplyTags(contentTags)
            
            addFileToTabs()
            
        else:
        
            with open(filepath,"r",encoding="utf-8") as file:
                try:
                    text.insert("1.0",file.read())
                except UnicodeDecodeError:
                    return
            
        window.title(f"TopNote V{VERSION} -- {filepath}")
        
        findAndApplyTags()
        update()
        
        saved = True
        savedLabel.configure(text=f"Sauvegarde : {'oui' if saved else 'non'}")
        
    except:
        pass

    # // si le fichier n'existe plus, on enlève le filepath
    if not checkPath(filepath):
        filepath = ''


def uninstall() -> None:
    
    """
    uninstalls the app's files
    """
    
    def removeAllFilesBlyattHahahahaaha(pathToObliterate : str) -> None:
        
        """
        Bruteforce delete with recursion :)
        """
        
        # // S'il n'y a aucun fichier dans le dossier on se barre
        if not tuple(walk(pathToObliterate)):
            print(pathToObliterate)
            return
        
        # // On supprime tous les fichiers du dossier
        for file in tuple(walk(pathToObliterate))[0][2]:
            remove(f'{pathToObliterate}/{file}')
        
        # // Si on trouve un dossier -> recursion -> plus de fichiers dans le dossier -> on supprime le dossier
        for folder in tuple(walk(pathToObliterate))[0][1]:
            removeAllFilesBlyattHahahahaaha(f'{pathToObliterate}/{folder}')
            
            # // Parfois le dossier se suicide donc voila
            if path.exists(f'{pathToObliterate}/{folder}'):
                removedirs(f'{pathToObliterate}/{folder}')

    
    if messagebox.askquestion("Désinstaller",message="Voulez-vous vraimnet désinstaller l'application ?") == "yes":
        try:
            if path.exists("C:/Np--"):
                
                for file in tuple(walk('C:/Np--/tags'))[0][2]:
                    remove(f'C:/Np--/tags/{file}')
                    
                removedirs("C:/Np--/tags")
                
                for file in NPFILES:
                    remove(file)

                removedirs("C:/Np--")
                
            messagebox.showinfo(title="Success",message=f"Les fichiers on bien été supprimés !")

        except:
            
            if messagebox.askquestion("Désinstaller",message="Il semblerait que des fichiers inconnus sont présents dans le dossier de l'application, voulez vous les supprimer ?") == "yes":
                
                try:
                    removeAllFilesBlyattHahahahaaha("C:/Np--")
                    messagebox.showinfo(title="Success",message=f"Les fichiers on bien été supprimés !")
                except:
                    messagebox.showerror(title="Error",message=f"Les fichiers n'ont pas pu être désinstallés -- Supprimmez manuellement 'C:/Np--'")


def openedwindow() -> None:

    """
    Opens the window to see recently opened files (Tab system)
    """
    
    global openedWindows

    op_window : CTk = CTk()
    op_window.title("Onglets ouverts")
    op_window.geometry('330x300')
    
    op_window.iconbitmap(resource_path("Ressources/Images/logo.ico"))
    
    openedWindows.append(op_window)
    
    frame = CTkScrollableFrame(op_window,width=300,height=300)
    frame.pack()
    
    duplicates : set[str] = set()# // there is always an unwanted "\n"
    content : list[str] = []

    try:
        with open(openedFile,"r",encoding='utf-8') as file:
            content : list[str] = file.readlines()
            
            while "\n" in content:
                content.remove("\n")
            
    except FileNotFoundError:
        errorLabel = CTkLabel(op_window,text="Aucun fichier trouvé")
        errorLabel.pack()
        op_window.mainloop()
        
        with open(openedFile,"w"):pass

        return 0

    with open(openedFile,"w"):pass
    
    if (validPaths := len(content)) > 20:
        content = content[validPaths-20:]

    with open(openedFile,"a",encoding='utf-8') as file:
        for path in content:
            # // avoid having the same path multiple times
            path = path.replace("\n","")
            
            if path in duplicates:
                continue
            else:
                if checkPath(path): # // checks if the path exists
                    duplicates.add(path)
                    file.write(path + "\n")
                else:
                    continue
    
    if not validPaths:
        op_window.geometry('200x200')
        
        infoLabel = CTkLabel(op_window,text='Aucun onglet ouvert')
        infoLabel.pack()
    
    del duplicates,content,validPaths

    def loadFile(fp : str) -> None:
        
        """
        Loads a new file content from the opened window

        - Asks if user wants to save or not
        - Clears existing text
        - Loads a new file
        """
        
        global op_window,saved

        global text,filepath,saved

        with open(infoFile,"w",encoding='utf-8') as info:
            info.write(fp)

        # // if we want to save
        if not saved and messagebox.askquestion("Save",message="Voulez-vous sauvegarder ce fichier ?") == "yes":
            save()

            try:
                text.delete("1.0",END)
                with open(fp,"r",encoding='utf-8') as file:
                    text.insert("1.0",file.read())
                    
                filepath = fp
                saved = True
            
            # // If the tab's file does not exist
            except:
                with open(openedFile,"r",encoding='utf-8') as file:
                    textP = file.read().replace(fp,"")

                with open(openedFile,"a",encoding='utf-8') as file:
                    file.write(textP)

                del textP

        # // if we do not want to save
        else:
            try:
                text.delete("1.0",END)
                with open(fp,"r",encoding='utf-8') as file:
                    text.insert("1.0",file.read())
                    
                filepath = fp
                saved = True
                
            # // If the tab's file does not exist
            except:
                
                with open(openedFile,"r+",encoding='utf-8') as file:
                    textP = file.read().replace(fp,"")
                with open(openedFile,"w",encoding='utf-8') as file:
                    file.write(textP)
                    
                del textP
        
        window.title(f"TopNote V{VERSION} -- {filepath}")
        findAndApplyTags()
        
        # // We update the file that loads TopNote with a file (try to understand that)
        saveCurrPath()

        del fp
        text.focus()
        update()
        saved = True
        

    with open(openedFile,"r",encoding='utf-8') as file:
        
        for f in file.read().splitlines():
            
            # // reduces the lengh of the filepath if it is too long ♥
            if len(f) > 47:
                reduced = f'{f[:15]}...{f[-30:]}'
            else:
                reduced = f
            
            if checkPath(f):
                FPbutton = CTkButton(frame,text=reduced,command=lambda k=f.replace("\n","") :loadFile(k),width=290)
                FPbutton.pack(pady=3)
            else:
                with open(openedFile,"r+",encoding='utf-8') as file:
                    textP = file.read().replace(f,"")
                with open(openedFile,"w",encoding='utf-8') as file:
                    file.write(textP)

    update()
    window.title(f"TopNote V{VERSION} -- {filepath}")
    
    op_window.protocol("WM_DELETE_WINDOW", lambda: safeCloseWindow(op_window))
    op_window.mainloop()

    del op_window


def closeTab() -> None:
    
    """
    Closes the current tab
    """
    
    global filepath
    
    if not checkPath(openedFile):
        open(openedFile,"w").close()
        return None
    
    with open(openedFile,"r",encoding='utf-8') as file:
        content = file.read()
        
    # // On retire l'onglet actuel
    content = content.replace(filepath,"")
    
    with open(openedFile,"w",encoding='utf-8') as file:
        file.write(content)
        
    with open(openedFile,"r",encoding='utf-8') as file:
        newTab = file.readlines()
    
    for path in newTab:
        if path != "\n":
            filepath = path.replace("\n","")
            break
    else:
        filepath = ""
    
    text.delete("1.0",END)
    
    with open(filepath,"r",encoding='utf-8') as newFile:
        text.insert(1.0,newFile.read())
        
    window.title(f"TopNote V{VERSION} -- {filepath}")
    
    # // We update the file that loads TopNote with a file (try to understand that)
    saveCurrPath()


def update(event : str = '') -> None:
    
    """
    Code that is run every time an event is detected
    """
    global saved,filepath
    
    if text.edit_modified() and event:
        text.edit_modified(False)
        saved = False
    
    savedLabel.configure(text=f"Sauvegardé : {'oui' if saved else 'non'}")
    char_label.configure(text=f"Nombre de caractères: {len(text.get("1.0", "end-1c"))}")

    if autosave and filepath:
        save()


def font_size_plus() -> None:

    """
    Increases font size
    """

    global font_size,testlabel
    
    textwid = text.winfo_width()
    font_size += 1
    text.configure(font=("Arial",font_size),width=textwid+1)
    testlabel.configure(text="Taille de la police: "+str(font_size))

    changeSetting('font-size',font_size)
    updateFonts()

def font_size_minus() -> None:

    """
    Decreases font size
    """

    global font_size,testlabel
    
    if font_size > 1:
        textwid = text.winfo_width()
        font_size -= 1
        text.configure(font=("Arial",font_size),width=textwid-1)
        testlabel.configure(text="Taille de la police: "+str(font_size))

    changeSetting('font-size',font_size)
    updateFonts()


def settingwindow() -> None:

    """
    Opens the settings window
    """

    global testlabel, new_window, openedWindows

    def ChangeASState() -> None:
        """
        Changes the autosave parameter
        """
        global autosave
        
        autosave = not autosave
        as_button.configure(text="Désactiver la sauvegarde automatique" if autosave else "Activer la sauvegarde automatique")
        
        changeSetting('auto-save',autosave)
        
    def session() -> None:
        
        """
        Changes the delTabsUponStartUp setting
        """
        
        global delTabsUponStartUp,TkdelTabsUponStartUp
        
        TkdelTabsUponStartUp = StringVar(value="False") if delTabsUponStartUp else StringVar(value="True")
        delTabsUponStartUp = not delTabsUponStartUp
        
        changeSetting('delTabsUponStartUp',delTabsUponStartUp)
        
    def tags() -> None:
        
        """
        Changes the remember-tags setting
        """
        
        global rememberTags,TkrememberTags
        
        TkrememberTags = StringVar(value="False") if rememberTags else StringVar(value="True")
        rememberTags = not rememberTags
        
        changeSetting('remember-tags',rememberTags)

    new_window = CTk()
    
    new_window.iconbitmap(resource_path("Ressources/Images/logo.ico"))
    
    openedWindows.append(new_window)
    
    new_window.title("Paramètres")
    new_window.geometry("270x200")

    # ==================== Frame for font size controls ====================
    font_frame = CTkFrame(new_window)
    font_frame.pack(pady=10)

    plus_button = CTkButton(font_frame, text="+", command=font_size_plus, width=30)
    plus_button.grid(row=0, column=0, padx=5)

    testlabel = CTkLabel(font_frame, text=f"Taille de la police: {font_size}")
    testlabel.grid(row=0, column=1, padx=5)

    minus_button = CTkButton(font_frame, text="-", command=font_size_minus, width=30)
    minus_button.grid(row=0, column=2, padx=5)

    # ==================== Auto-save toggle button ====================
    as_button = CTkButton(new_window, text="Désactiver la sauvegarde automatique" if autosave else "Activer la sauvegarde automatique", command=ChangeASState)
    as_button.pack(pady=10)
    
    # ==================== Delete previous session on startup ====================
    sessionframe = CTkFrame(new_window,border_width=10,width=250)
    sessionframe.pack()
    
    sessionButton = CTkCheckBox(sessionframe,text="Supprimer les onglets au démarrage",command=session,onvalue="True",offvalue="False",variable=TkdelTabsUponStartUp)
    sessionButton.grid(column=1,row=0)
    
    # ==================== Remember the tags when saving a file ====================
    tagframe = CTkFrame(new_window,border_width=10,width=250)
    tagframe.pack()
    
    tagButton = CTkCheckBox(tagframe,text="Se souvenir des tags",command=tags,onvalue="True",offvalue="False",variable=TkrememberTags)
    tagButton.grid(column=1,row=0)

    # ==================== OK button to close the window ====================
    ok_button = CTkButton(new_window, text="OK", command=lambda : safeCloseWindow(new_window))
    ok_button.pack(pady=10)

    new_window.protocol("WM_DELETE_WINDOW", lambda: safeCloseWindow(new_window))
    new_window.mainloop()

def delete_all() -> None:
    
    """
    Deletes the whole text if the user agrees
    """
    
    if messagebox.askquestion("Tout supprimer",message="Voulez vous supprimer tout le texte ?") == "yes":
        text.delete("1.0",END)
        
    update()

def replace_window(event : int = 0) -> None:

    """
    Opens the replace window
    """

    global text,openedWindows

    def replace() -> None:
        
        """
        Replaces an element of the text (multiple elements can be replaced at once if they are separated with ';')
        """
        
        rep_chars = old_entry.get().split(";")
        text_content = text.get("1.0", "end-1c")

        for i in rep_chars:
            text_content = text_content.replace(i,new_entry.get())

        text.delete(1.0,END)
        text.insert(1.0,text_content)
        
        update()

        del text_content

    repwindow = CTk()
    
    openedWindows.append(repwindow)
    
    repwindow.title("Remplacer")
    repwindow.geometry("330x150")
    repwindow.iconbitmap(resource_path("Ressources/Images/logo.ico"))

    old_label = CTkLabel(repwindow,text="Remplacer :\t")
    old_label.grid(row=2,column=1)

    new_label = CTkLabel(repwindow,text="Par :\t")
    new_label.grid(row=3,column=1)

    old_entry = CTkEntry(repwindow)
    old_entry.grid(row=2,column=2,columnspan=2)

    new_entry = CTkEntry(repwindow)
    new_entry.grid(row=3,column=2,columnspan=2)

    ok_button = CTkButton(repwindow,text="Appliquer",command=replace)
    ok_button.grid(column=1,row=4,pady=(30,0),padx=20)

    close_button = CTkButton(repwindow,text="Fermer",command=lambda: safeCloseWindow(repwindow))
    close_button.grid(column=2,row=4,pady=(30,0))

    try:
        old_entry.insert(0,text.get('sel.first','sel.last'))
    except:
        pass

    repwindow.protocol("WM_DELETE_WINDOW", lambda: safeCloseWindow(repwindow))
    repwindow.mainloop()


def ctrl_zoom(event : int = 0) -> str:
    
    global font_size,testlabel
    
    if event.delta > 0:
        
        textwid = text.winfo_width()
        
        font_size += 1
        text.configure(font=("Arial",font_size),width=textwid+1)

        changeSetting('font-size',font_size)
        updateFonts()
        
    elif font_size > 1:
            
        textwid = text.winfo_width()
        
        font_size -= 1
        text.configure(font=("Arial",font_size),width=textwid+1)

        changeSetting('font-size',font_size)
        updateFonts()
        
    return 'break'


def find_window(event : int = 0) -> None:

    """
    Opens the find window
    """
    
    global current_start,current_word
    
    current_start = '1.0'
    current_word = ""
    
    def revomeTag(event : int = 0) -> None:
        
        """
        Removes the highlight tag when the find window is closed
        """
        
        try:
            text.tag_remove("F_HIGH",1.0,END)
        except:
            pass

    def find(event : int = 0,nextT : bool = False) -> None:
        
        """
        Finds the first occurence of the chosen word in the text
        Gets the next occurence if nextT is set to True
        """
        
        global current_start,current_word,openedWindows
        
        # // Creates a new textbox to search in a casefolded version of the text
        newText = CTkTextbox(findwindow)
        newText.insert(1.0,text.get("1.0",'end-1c').casefold())
        
        if casefoldCheck.get() == "True":
            chosenText = newText
            word = entry.get().casefold()
        else:
            chosenText = text
            word = entry.get()
        
        text.tag_config("F_HIGH",background="violet")
        found = chosenText.search(word,current_start)
            
        del newText
        
        # // If word is not found
        if not found:
            current_word = word
            
            # // On affiche un message différent si on cherche une lettre ou un mot
            if len(word) > 1:
                count_label.configure(findwindow,text=f'Le mot "{word}" n{"'"}est pas présent dans le texte !')
            else:
                count_label.configure(findwindow,text=f'La lettre "{word}" n{"'"}est pas présente dans le texte !')
                
            revomeTag()
            
            return None
        
        # // If there is no word
        elif not word:
            current_word = word
            return None
        
        index = found.index(".")
        
        if word != current_word:
            
            found = chosenText.search(word,'1.0')
            index = found.index(".")
            current_start = f'{found[:index]}.{int(found[index+1:])+len(word)}'
            
        else:
            
            if not nextT:
                return None
            
            current_start = f'{found[:index]}.{int(found[index+1:])+len(word)}'
        
            
        current_word = word
        text.tag_remove("F_HIGH",1.0,END)
        
        if found:
            text.tag_add("F_HIGH",found,current_start)
            text.see(found)
        
        if len(word) > 1:
            count_label.configure(findwindow,text=f'Le mot "{word}" apparaît {chosenText.get("1.0", "end-1c").count(word)} fois dans le texte !')
        else:
            count_label.configure(findwindow,text=f'La lettre "{word}" apparaît {chosenText.get("1.0", "end-1c").count(word)} fois dans le texte !')


    findwindow = CTk()
    
    findwindow.iconbitmap(resource_path("Ressources/Images/logo.ico"))
    
    openedWindows.append(findwindow)
    
    findwindow.title("Chercher un élément")
    findwindow.geometry("300x80")

    findFrame = CTkFrame(findwindow)
    
    findFrame.pack(pady=10)
    
    count_label = CTkLabel(findwindow,text='')
    count_label.pack(pady=5)

    entry = CTkEntry(findFrame,placeholder_text='Chercher')
    entry.focus()
    entry.grid(row=1,column=1)

    find_button = CTkButton(findFrame,text="Suivant",command=lambda : find(nextT=True),width=15)
    find_button.grid(column=2,row=1,padx=20)

    close_button = CTkButton(findFrame,text="Fermer",command=lambda: safeCloseWindow(findwindow),width=15)
    close_button.grid(column=3,row=1)
    
    casefoldCheck = CTkCheckBox(findFrame,text="Ignorer la case",command=lambda : find(nextT=True),onvalue="True",offvalue="False")
    casefoldCheck.grid(column=1,row=2,columnspan=3,pady=5)

    findwindow.bind('<Key>',find)
    findwindow.bind('<Destroy>',lambda event : revomeTag())

    try:
        entry.insert(0,text.get('sel.first','sel.last'))
        find()
    except:
        pass
    
    findwindow.protocol("WM_DELETE_WINDOW", lambda: safeCloseWindow(findwindow))
    findwindow.mainloop()

def see_window() -> None:

    """
    Opens the window to choose which line to look to
    """
    
    global openedWindows

    def see() -> None:

        line = entry.get()
        try:
            text.see(line)
        except:
            try:
                text.see(f"{line}.0")
            except:
                messagebox.showinfo(title="Syntax error",message=f"invalid syntax")
        safeCloseWindow(seewindow)

    seewindow = CTk()
    
    seewindow.iconbitmap(resource_path("Ressources/Images/logo.ico"))
    openedWindows.append(seewindow)
    
    seewindow.title("Look")
    seewindow.geometry("400x100")

    see_label = CTkLabel(seewindow,text="")
    see_label.grid(row=2,column=1)

    info_label = CTkLabel(seewindow,text="\tLook at line :")
    info_label.grid(row=1,column=1)

    entry = CTkEntry(seewindow)
    entry.grid(row=1,column=2,columnspan=2)

    see_button = CTkButton(seewindow,text="Appliquer",command=see)
    see_button.grid(column=1,row=4,padx=40)

    close_button = CTkButton(seewindow,text="Fermer",command=lambda: safeCloseWindow(seewindow))
    close_button.grid(column=2,row=4,padx=5)

    seewindow.protocol("WM_DELETE_WINDOW", lambda: safeCloseWindow(seewindow))
    seewindow.mainloop()


def infoWindow() -> None:
    
    global openedWindows
    
    informationWindow = CTk()
    informationWindow.iconbitmap(resource_path("Ressources/Images/logo.ico"))
    openedWindows.append(informationWindow)
    
    informationWindow.title('Information')
    informationWindow.geometry('300x250')
    
    # ==================== Menu (switch between info in selection and in all the text) ====================
    optionsFrame = CTkFrame(informationWindow)
    optionsFrame.pack(fill='x',pady=10)
    
    infoFrame = CTkFrame(informationWindow,width=280,height=200)
    infoFrame.pack()
    
    infoFrame.pack_propagate(False)
    
    selectionInfoButton = CTkButton(optionsFrame,text="Dans la sélection",command=lambda : updateInfo(mode="selection"),width=150)
    selectionInfoButton.pack(side='right')
    
    allInfoButton = CTkButton(optionsFrame,text="Dans tout le texte",command=lambda : updateInfo(mode="all"),width=150)
    allInfoButton.pack(side='left')
    
    def updateInfo(mode : str) -> None:
        
        for widget in infoFrame.winfo_children():
            widget.destroy()
        
        if mode == "selection":
            try:
                content = text.get('sel.first','sel.last').replace('-',' ')
            except:
                ErrorLabel = CTkLabel(infoFrame,text="Aucun texte sélectionné !")
                ErrorLabel.pack()
                return None
        
        else:
            content = text.get("1.0", "end-1c").replace('-',' ')
        
        # ==================== Characters ====================
        charAmountLabel = CTkLabel(infoFrame,text=f'Nombre de caractères : {len(content) - 1}')
        charAmountLabel.pack()
        
        # ==================== Characters (no space) ====================
        charAmountLabel = CTkLabel(infoFrame,text=f'Nombre de caractères (sans espaces): {len(content.replace(" ","")) - 1}')
        charAmountLabel.pack()
        
        # ==================== Line amount ====================
        lineAmountLabel = CTkLabel(infoFrame,text=f'Nombre de lignes : {content.count('\n') + 1}')
        lineAmountLabel.pack()
        
        # ==================== Word amount ====================
        wordAmountLabel = CTkLabel(infoFrame,text=f'Nombre de mots : Chargement...')
        wordAmountLabel.pack()
        
        # ==================== Read Time ====================
        readTimeLabel = CTkLabel(infoFrame,text=f"Temps d'élocution : Chargement...")
        readTimeLabel.pack()
        
        # ==================== Vocab Density ====================
        vocabDensityLabel = CTkLabel(infoFrame,text=f"Densité du vocabulaire : Chargement...")
        vocabDensityLabel.pack()
        
        # // get word amount
        def getWordAmount() -> None:
            
            words = (i for i in content.split() if i)

            if len(content) > 100_000_000_000:
                wordAmountLabel.configure(text=f'Texte trop long !')
                del words
                
                return None
            
            valid_word_amount : int = 0
            valid_words : set[str] = set()
            
            isalnum = str.isalnum  # wtf

            for w in words:
                if isalnum(w):
                    valid_word_amount += 1
                    valid_words.add(w)
                else:
                    for c in w:
                        if isalnum(c):
                            valid_word_amount += 1
                            valid_words.add(w)
                            break
                    
            wordAmountLabel.configure(text=f'Nombre de mots : {valid_word_amount}')
            timeToRead = round(valid_word_amount / 135,2)
            readTimeLabel.configure(text=f"Temps d'élocution : {timeToRead} minutes")
            
            vocabDensity = len(valid_words)
            vocabDensityLabel.configure(text=f"Densité du vocabulaire : {vocabDensity}")

        # ==================== Words ====================
        informationWindow.after(50,getWordAmount)


    updateInfo(mode="all")
    
    # ==================== Window ====================
    informationWindow.protocol("WM_DELETE_WINDOW", lambda: safeCloseWindow(informationWindow))
    informationWindow.mainloop()

# /====================/ Window /====================/

window = CTk()

TkdelTabsUponStartUp = StringVar(value="True")
delTabsUponStartUp = True

menubar = Menu(window,activebackground="#1D1E1E",activeforeground='white')
window.configure(menu=menubar)

# /====================/ File Menu /====================/
filemenu = Menu(menubar,tearoff=0,background="#1D1E1E",foreground='white',activeborderwidth=2)
menubar.add_cascade(label="Fichier",menu=filemenu)
filemenu.add_command(label="Ouvrir",command=openfile)
filemenu.add_command(label="Nouvelle Fenêtre",command=newFileWindow)
filemenu.add_separator()
filemenu.add_command(label="Sauvegarder en tant que",command=savefile)
filemenu.add_command(label="Sauvegarder (ctrl+s)",command=save)
filemenu.add_command(label="Exporter en PDF",command=exportToPdf)
filemenu.add_separator()
filemenu.add_command(label="Onglets",command=openedwindow)
filemenu.add_command(label="Supprimer l'onglet",command=closeTab)
filemenu.add_separator()
filemenu.add_command(label="Renommer",command=renameFile)
filemenu.add_command(label="Actualiser le fichier",command=reloadFile)
filemenu.add_command(label="Supprimer le fichier",command=deleteFile)
filemenu.add_separator()
filemenu.add_command(label="Fermer",command=lambda: safeCloseWindow(window,main=True))

# /====================/ Edit Menu /====================/
editmenu = Menu(menubar,tearoff=0,background="#1D1E1E",foreground='white',activeborderwidth=2)
menubar.add_cascade(label="Modifier",menu=editmenu)
editmenu.add_command(label="Tout supprimer",command=delete_all)
editmenu.add_command(label="Regarder la ligne",command=see_window)
editmenu.add_separator()
editmenu.add_command(label="Remplacer (ctrl+r)",command=replace_window)
editmenu.add_command(label="Chercher (ctrl+f)",command=find_window)
editmenu.add_separator()
editmenu.add_command(label="Couper",command=lambda:rightEvents('cut'))
editmenu.add_command(label="Copier",command=lambda:rightEvents('copy'))
editmenu.add_command(label="Coller",command=lambda:rightEvents('paste'))

# /====================/ Settings Menu /====================/
settings_menu = Menu(menubar,tearoff=0,background="#1D1E1E",foreground='white',activeborderwidth=2)
menubar.add_cascade(label="Paramètres",menu=settings_menu)
settings_menu.add_command(label="Paramètres",command=settingwindow)
settings_menu.add_command(label="Informations du texte",command=infoWindow)
settings_menu.add_separator()
settings_menu.add_command(label="Désinstaller",command=uninstall)

# /====================/ Text Menu /====================/
textMenu = Menu(menubar,tearoff=0,background="#1D1E1E",foreground='white',activeborderwidth=2)
menubar.add_cascade(label="Texte",menu=textMenu)
textMenu.add_command(label='Gras',command=lambda : changeTextStyle('bold'))
textMenu.add_command(label='Souligner',command=lambda : changeTextStyle('underLine'))
textMenu.add_separator()
textMenu.add_command(label='Surligner',command=lambda : changeTextStyle('overLine'))
textMenu.add_separator()
textMenu.add_command(label='Enlever dans selection',command=lambda : changeTextStyle('remove-sel'))
textMenu.add_command(label='Enlever tout',command=lambda : changeTextStyle('remove-all'))

# /====================/ Orthograph Menu /====================/
orthMenu = Menu(menubar,tearoff=0,background="#1D1E1E",foreground='white',activeborderwidth=2)
menubar.add_cascade(label="Orthographe",menu=orthMenu)
orthMenu.add_command(label='Définir un dictionnaire',command=loadDictionnary)
orthMenu.add_command(label="Vérifier l'orthographe",command=checkOrth)
orthMenu.add_command(label="Retirer le surlignage",command=delFHIGH)
orthMenu.add_separator()
orthMenu.add_command(label="Ajouter la sélection au dictionnaire",command=addWordToDictionnary)
orthMenu.add_command(label="Retirer la sélection du dictionnaire",command=removeWordFromDictionnary)

text = CTkTextbox(window,width=650,font=("Arial",font_size),wrap=WORD,undo=True)
text.focus()
text.pack(fill="both",expand=True)
text.bind('<<Modified>>',update)

info_Frame = CTkFrame(window)
info_Frame.pack(fill="x")

char_label = CTkLabel(info_Frame,text="Nombre de caractères: 0",width=100)
char_label.grid(column=0,row=0,columnspan=3,padx=20)

font_label = CTkLabel(info_Frame,text=f"Taille de la police : {font_size}")
font_label.grid(column=5,row=0,padx=20)

autoSave_label = CTkLabel(info_Frame,text=f"Sauvegarde automatique : {'oui' if autosave else 'non'}")
autoSave_label.grid(column=6,row=0,padx=20)

savedLabel = CTkLabel(info_Frame,text=f"Sauvegarde : {'oui' if saved else 'non'}")
savedLabel.grid(column=7,row=0,padx=20)

rightClickMenu = Menu(window, tearoff = 0)
rightClickMenu.add_command(label="Couper",command=lambda:rightEvents('cut'))
rightClickMenu.add_command(label="Copier",command=lambda:rightEvents('copy'))
rightClickMenu.add_command(label="Coller",command=lambda:rightEvents('paste'))
rightClickMenu.add_separator()
rightClickMenu.add_command(label='Gras',command=lambda : changeTextStyle('bold'))
rightClickMenu.add_command(label='Souligner',command=lambda : changeTextStyle('underLine'))
rightClickMenu.add_command(label='Surligner',command=lambda : changeTextStyle('overLine'))

text.bind("<Button-3>", rightClickPopUp)
text.bind("<Control-MouseWheel>", ctrl_zoom)

window.bind("<Key>",update)
window.bind('<Control-s>',save)
window.bind('<Control-f>',find_window)
window.bind('<Control-r>',replace_window)

window.geometry("950x650")
window.title(f"TopNote V{VERSION}")

window.iconbitmap(resource_path("Ressources/Images/logo.ico"))

init()
text.edit_modified(False)

window.protocol("WM_DELETE_WINDOW", lambda: safeCloseWindow(window,main=True))
window.mainloop()