import ctypes
import json
from pathlib import Path

LANGUAGES = {"pt": "Português", "en": "English"}

TEXTS = {
    "pt": {
        "install_title": "Instalando o Avalon Hover",
        "install_body": "Isso só acontece na primeira vez e pode levar alguns minutos.",
        "install_failed": "Não consegui instalar tudo o que o Avalon Hover precisa.\n\nConfira sua internet e tente abrir de novo. Os detalhes ficam no arquivo avalon_hover.log.",
        "missing_library": "Falta instalar uma parte do Avalon Hover ({name}).\n\nFeche e abra o Avalon Hover de novo para ele instalar o que falta.",
        "hotkey_taken": "O atalho {hotkey} já é usado por outro programa. Escolha outro no painel.",
        "label_GOLD": "Baú Dourado",
        "label_BLUE": "Baú Azul",
        "label_GREEN": "Baú Verde",
        "label_DUNGEON": "Masmorra de Grupo",
        "label_LOGS": "Madeira",
        "label_ORE": "Minério",
        "label_ROCK": "Pedra",
        "label_HIDE": "Pelego / Couro",
        "label_COTTON": "Algodão / Fibra",
        "badge_guide": "GUIA",
        "similar_to": "Parecido com: {names}",
        "check_tooltip": "Confira o nome no tooltip do jogo.",
        "not_registered": "Esta Avalon não está no albionroads.",
        "save_tip": "Entre nela, abra o mapa (N) e aperte {hotkey} para salvar no seu guia.",
        "save_tip_default": "o atalho de salvar",
        "read_warning": "Li \"{read}\", confira o nome.",
        "from_guide": "Do seu guia (não está no albionroads)",
        "no_data": "Sem dados no albionroads",
        "royal_city": "Cidade da Royal",
        "royal_zone_azul": "Zona azul da Royal",
        "royal_zone_amarela": "Zona amarela da Royal",
        "royal_zone_vermelha": "Zona vermelha da Royal",
        "portal_here": "Portal para a Royal fica aqui",
        "no_route": "Sem caminho conhecido até a Royal",
        "to_royal": "Até a Royal",
        "maps_one": "{n} mapa",
        "maps_many": "{n} mapas",
        "exit": "Saída",
        "card_maps": "Lista de Avalons",
        "card_hotkeys": "Atalhos",
        "card_options": "Opções",
        "update": "Atualizar",
        "hotkey_favorite": "Favoritar a Avalon atual",
        "hotkey_save": "Salvar no guia (mapa aberto)",
        "apply": "Aplicar",
        "autostart": "Abrir junto com o Windows",
        "open_guide": "Abrir meu guia",
        "desktop_shortcut": "Atalho na área de trabalho",
        "language": "Idioma",
        "panel_footer": "Fechar esta janela não desliga o app.\nEle continua no ícone perto do relógio.",
        "quit": "Sair",
        "status_paused": "Pausado",
        "status_active": "Ativo: passe o mouse nas Avalons",
        "activate": "Ativar",
        "pause": "Pausar",
        "avalon_count": "{n} Avalons do albionroads",
        "still_running": "O Avalon Hover continua rodando no ícone perto do relógio.",
        "focus_albion": "Deixe a janela do Albion em foco e tente de novo.",
        "zone_not_found": "Não reconheci o nome do mapa no canto inferior direito.",
        "favorite_removed": "Removida dos favoritos: {name}",
        "favorite_added": "★ Favoritada: {name}",
        "open_map_first": "Abra o mapa (N) antes de salvar.",
        "avalon_not_read": "Não reconheci o nome da Avalon. Tente de novo.",
        "only_avalons": "O guia só salva Avalons. {name} não é uma Avalon.",
        "already_registered": " (essa já está no albionroads)",
        "layout_saved": "Layout salvo no seu guia: {name}{extra}. Contando o conteúdo...",
        "confirm_title": "Confirme o conteúdo - {name}",
        "confirm_body": "Detectei isto no mapa. Confira e corrija se precisar.",
        "tier": "Tier",
        "save": "Salvar",
        "cancel": "Cancelar",
        "content_saved": "Conteúdo salvo no seu guia: {name}",
        "paused_toast": "Avalon Hover pausado",
        "active_toast": "Avalon Hover ativo de novo",
        "updating": "Atualizando a lista de Avalons do albionroads...",
        "update_failed": "Não consegui atualizar a lista agora. Tente mais tarde.",
        "updated": "Lista atualizada: {n} Avalons.",
        "autostart_on": "Vai abrir junto com o Windows",
        "autostart_off": "Não vai mais abrir junto com o Windows",
        "shortcut_ok": "Atalho criado na área de trabalho",
        "shortcut_failed": "Não consegui criar o atalho",
        "tray_open_panel": "Abrir painel",
        "tray_paused": "Pausado",
        "tray_update": "Atualizar lista de Avalons",
        "tray_shortcut": "Criar atalho na área de trabalho",
        "hotkeys_equal": "Os dois atalhos precisam ser diferentes.",
        "hotkeys_saved": "Atalhos salvos: favoritar {favorite}, salvar no guia {save}.",
        "running": "O Avalon Hover está rodando. O ícone fica perto do relógio.",
        "first_maps": "Baixando a lista de Avalons do albionroads pela primeira vez...",
        "language_changed": "Idioma: Português",
    },
    "en": {
        "install_title": "Installing Avalon Hover",
        "install_body": "This only happens the first time and may take a few minutes.",
        "install_failed": "I couldn't install everything Avalon Hover needs.\n\nCheck your internet connection and open it again. Details are in the avalon_hover.log file.",
        "missing_library": "A part of Avalon Hover is missing ({name}).\n\nClose and open Avalon Hover again so it can install what is missing.",
        "hotkey_taken": "The shortcut {hotkey} is already used by another program. Pick another one in the panel.",
        "label_GOLD": "Gold Chest",
        "label_BLUE": "Blue Chest",
        "label_GREEN": "Green Chest",
        "label_DUNGEON": "Group Dungeon",
        "label_LOGS": "Wood",
        "label_ORE": "Ore",
        "label_ROCK": "Stone",
        "label_HIDE": "Hide",
        "label_COTTON": "Fiber",
        "badge_guide": "GUIDE",
        "similar_to": "Similar to: {names}",
        "check_tooltip": "Check the name in the game's tooltip.",
        "not_registered": "This Avalon is not on albionroads.",
        "save_tip": "Go inside, open the map (N) and press {hotkey} to save it to your guide.",
        "save_tip_default": "the save shortcut",
        "read_warning": "I read \"{read}\", check the name.",
        "from_guide": "From your guide (not on albionroads)",
        "no_data": "No data on albionroads",
        "royal_city": "Royal Continent city",
        "royal_zone_azul": "Royal Continent blue zone",
        "royal_zone_amarela": "Royal Continent yellow zone",
        "royal_zone_vermelha": "Royal Continent red zone",
        "portal_here": "The portal to the Royal Continent is here",
        "no_route": "No known route to the Royal Continent",
        "to_royal": "To the Royals",
        "maps_one": "{n} zone",
        "maps_many": "{n} zones",
        "exit": "Exit",
        "card_maps": "Avalon list",
        "card_hotkeys": "Shortcuts",
        "card_options": "Options",
        "update": "Update",
        "hotkey_favorite": "Favorite the current Avalon",
        "hotkey_save": "Save to guide (map open)",
        "apply": "Apply",
        "autostart": "Start with Windows",
        "open_guide": "Open my guide",
        "desktop_shortcut": "Desktop shortcut",
        "language": "Language",
        "panel_footer": "Closing this window does not turn the app off.\nIt keeps running in the icon near the clock.",
        "quit": "Quit",
        "status_paused": "Paused",
        "status_active": "Active: hover over the Avalons",
        "activate": "Activate",
        "pause": "Pause",
        "avalon_count": "{n} Avalons from albionroads",
        "still_running": "Avalon Hover keeps running in the icon near the clock.",
        "focus_albion": "Keep the Albion window focused and try again.",
        "zone_not_found": "I couldn't read the zone name in the bottom right corner.",
        "favorite_removed": "Removed from favorites: {name}",
        "favorite_added": "★ Favorited: {name}",
        "open_map_first": "Open the map (N) before saving.",
        "avalon_not_read": "I couldn't read the Avalon name. Try again.",
        "only_avalons": "The guide only saves Avalons. {name} is not an Avalon.",
        "already_registered": " (this one is already on albionroads)",
        "layout_saved": "Layout saved to your guide: {name}{extra}. Counting the content...",
        "confirm_title": "Confirm the content - {name}",
        "confirm_body": "This is what I found on the map. Check it and fix anything that is wrong.",
        "tier": "Tier",
        "save": "Save",
        "cancel": "Cancel",
        "content_saved": "Content saved to your guide: {name}",
        "paused_toast": "Avalon Hover paused",
        "active_toast": "Avalon Hover active again",
        "updating": "Updating the Avalon list from albionroads...",
        "update_failed": "I couldn't update the list right now. Try again later.",
        "updated": "List updated: {n} Avalons.",
        "autostart_on": "It will start with Windows",
        "autostart_off": "It will no longer start with Windows",
        "shortcut_ok": "Shortcut created on the desktop",
        "shortcut_failed": "I couldn't create the shortcut",
        "tray_open_panel": "Open panel",
        "tray_paused": "Paused",
        "tray_update": "Update Avalon list",
        "tray_shortcut": "Create desktop shortcut",
        "hotkeys_equal": "The two shortcuts must be different.",
        "hotkeys_saved": "Shortcuts saved: favorite {favorite}, save to guide {save}.",
        "running": "Avalon Hover is running. The icon is near the clock.",
        "first_maps": "Downloading the Avalon list from albionroads for the first time...",
        "language_changed": "Language: English",
    },
}

current = "pt"


def system_language():
    try:
        lang_id = ctypes.windll.kernel32.GetUserDefaultUILanguage()
    except Exception:
        return "en"
    return "pt" if lang_id & 0x3FF == 0x16 else "en"


def load(config_file):
    global current
    language = None
    try:
        language = json.loads(Path(config_file).read_text(encoding="utf-8")).get("language")
    except (OSError, ValueError):
        pass
    current = language if language in TEXTS else system_language()
    return current


def set_language(language):
    global current
    if language in TEXTS:
        current = language


def t(key, **values):
    text = TEXTS[current].get(key) or TEXTS["pt"].get(key) or key
    return text.format(**values) if values else text
