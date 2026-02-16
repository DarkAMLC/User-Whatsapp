#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import requests
from bs4 import BeautifulSoup
import unicodedata
from rapidfuzz import fuzz
import random
import time
import os
from datetime import datetime
# =========================
# REGLAS DE GENERACIÓN (18 PAÍSES)
# =========================
PHONE_RULES = {
    "54": {  # Argentina
        "country": "AR",
        "area_length": 2,
        "mobile_prefixes": ["11", "91", "92", "93", "94"],
        "subscriber_length": 8,
        "format": "area + prefix + subscriber"
    },
    "55": {  # Brasil
        "country": "BR",
        "area_length": 2,
        "mobile_first_digit": "9",
        "subscriber_length": 8,
        "format": "area + 9 + subscriber",
        "areas_validas": ["11", "12", "13", "14", "15", "16", "17", "18", "19",  # SP
                         "21", "22", "24",  # RJ
                         "27", "28",  # ES
                         "31", "32", "33", "34", "35", "37", "38",  # MG
                         "41", "42", "43", "44", "45", "46",  # PR
                         "47", "48", "49",  # SC
                         "51", "53", "54", "55",  # RS
                         "61", "62", "63", "64", "65", "66", "67", "68", "69",  # Centro-Oeste
                         "71", "73", "74", "75", "77", "79",  # BA
                         "81", "82", "83", "84", "85", "86", "87", "88", "89",  # Nordeste
                         "91", "92", "93", "94", "95", "96", "97", "98", "99"]  # Norte
    },
    "56": {  # Chile
        "country": "CL",
        "mobile_prefix": "9",
        "subscriber_length": 8,
        "format": "9 + subscriber"
    },
    "57": {  # Colombia
        "country": "CO",
        "area_length": 3,
        "mobile_prefixes": ["300", "301", "302", "303", "304", "305", "310", "311", "312", 
                           "313", "314", "315", "316", "317", "318", "319", "320", "321", 
                           "322", "323", "324", "350", "351"],
        "subscriber_length": 7,
        "format": "mobile_prefix + subscriber"
    },
    "593": {  # Ecuador
        "country": "EC",
        "mobile_prefix": "9",
        "subscriber_length": 8,
        "format": "9 + subscriber"
    },
    "34": {  # España
        "country": "ES",
        "mobile_prefixes": ["6", "7"],
        "subscriber_length": 8,
        "format": "mobile_prefix + subscriber"
    },
    "52": {  # México
        "country": "MX",
        "area_length": 2,
        "mobile_first_digit": "1",
        "subscriber_length": 7,
        "format": "area + 1 + subscriber",
        "areas_validas": ["33", "55", "81", "222", "442", "449", "656", "662", "664", "668"]
    },
    "51": {  # Perú
        "country": "PE",
        "mobile_prefix": "9",
        "subscriber_length": 8,
        "format": "9 + subscriber"
    },
    "1": {  # Estados Unidos
        "country": "US",
        "area_length": 3,
        "subscriber_length": 7,
        "format": "area + subscriber",
        "area_restrictions": ["0", "1"]
    },
    "58": {  # Venezuela
        "country": "VE",
        "area_length": 3,
        "mobile_prefixes": ["412", "414", "416", "424", "426"],
        "subscriber_length": 7,
        "format": "mobile_prefix + subscriber"
    },
    "598": {  # Uruguay
        "country": "UY",
        "mobile_prefix": "9",
        "subscriber_length": 7,
        "format": "9 + subscriber"
    },
    "595": {  # Paraguay
        "country": "PY",
        "area_length": 3,
        "mobile_prefixes": ["961", "962", "963", "971", "972", "973", "981", "982", 
                           "983", "984", "985", "986", "991", "992", "993", "994", "995"],
        "subscriber_length": 6,
        "format": "mobile_prefix + subscriber"
    },
    "33": {  # Francia
        "country": "FR",
        "mobile_prefixes": ["6", "7"],
        "subscriber_length": 8,
        "format": "mobile_prefix + subscriber"
    },
    "39": {  # Italia
        "country": "IT",
        "area_length": 2,
        "mobile_prefixes": ["31", "32", "33", "34", "35", "36", "37", "38", "39"],
        "subscriber_length": 8,
        "format": "mobile_prefix + subscriber"
    },
    "49": {  # Alemania
        "country": "DE",
        "area_length": 3,
        "mobile_prefixes": ["151", "152", "157", "159", "160", "162", "163", "170", 
                           "171", "172", "173", "174", "175", "176", "177", "178", "179"],
        "subscriber_length": [7, 8],
        "format": "mobile_prefix + subscriber"
    },
    "351": {  # Portugal
        "country": "PT",
        "mobile_prefix": "9",
        "subscriber_length": 8,
        "format": "9 + subscriber"
    },
    "44": {  # Reino Unido
        "country": "GB",
        "area_length": 2,
        "mobile_prefixes": ["74", "75", "76", "77", "78", "79"],
        "subscriber_length": 8,
        "format": "mobile_prefix + subscriber"
    },
    "591": {  # Bolivia
        "country": "BO",
        "mobile_prefixes": ["6", "7"],
        "subscriber_length": 7,
        "format": "mobile_prefix + subscriber"
    }
}
# =========================
# UTILIDADES
# =========================
def normalizar(texto):
    """Normaliza texto para comparación"""
    texto = unicodedata.normalize("NFD", texto)
    texto = texto.encode("ascii", "ignore").decode("utf-8")
    texto = texto.lower().strip()
    if texto.startswith("h"):
        texto = texto[1:]
    return texto
def es_valido_simple(numero):
    """Validaciones básicas de patrones"""
    if len(numero) < 4:
        return True
    if len(set(numero)) == 1:
        return False
    secuencia = "0123456789"
    if numero in secuencia or numero in secuencia[::-1]:
        return False
    if len(set(numero[::2])) == 1 and len(set(numero[1::2])) == 1 and len(numero) >= 6:
        return False
    for longitud in [2, 3]:
        patron = numero[:longitud]
        if patron * (len(numero) // longitud) == numero:
            return False
    return True

def generar_subscriber(longitud):
    """Genera número de abonado aleatorio válido"""
    intentos = 0
    max_intentos = 1000
    while intentos < max_intentos:
        if isinstance(longitud, list):
            long = random.choice(longitud)
        else:
            long = longitud
        subscriber = ''.join([str(random.randint(0, 9)) for _ in range(long)])
        if es_valido_simple(subscriber):
            return subscriber
        intentos += 1
    digits = list("0123456789")
    random.shuffle(digits)
    return ''.join(digits[:longitud if not isinstance(longitud, list) else longitud[0]])

# =========================
# GESTIÓN DE BÚSQUEDAS
# =========================
class LogBusquedas:
    """Gestiona el log de URLs visitadas para evitar duplicados"""
    def __init__(self, archivo_log="busquedas.log"):
        self.archivo_log = archivo_log
        self.urls_visitadas = set()
        self._cargar_log()
    def _cargar_log(self):
        """Carga URLs previamente visitadas"""
        if os.path.exists(self.archivo_log):
            with open(self.archivo_log, "r", encoding="utf-8") as f:
                for linea in f:
                    url = linea.strip().split(" -> ")[0] if " -> " in linea else linea.strip()
                    if url:
                        self.urls_visitadas.add(url)
    def ya_visitada(self, url):
        """Verifica si una URL ya fue visitada"""
        return url in self.urls_visitadas
    def registrar(self, url, resultado="Visitada"):
        """Registra una URL visitada en el log"""
        self.urls_visitadas.add(url)
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(self.archivo_log, "a", encoding="utf-8") as f:
            f.write(f"{url} -> {resultado} [{timestamp}]\n")

# =========================
# GENERADOR DE NÚMEROS
# =========================
class GeneradorNumeros:
    """Generar números telefónicos válidos según país y área"""
    def __init__(self, entrada_usuario):
        self.entrada = entrada_usuario.strip()
        self.country_code = None
        self.area_especifica = None
        self.reglas = None
        self._detectar_pais()
    def _detectar_pais(self):
        """Detecta el país y área desde la entrada del usuario"""
        if not self.entrada.isdigit():
            raise ValueError(" Entrada inválida. Solo números.")
        # Detectar país (ordenado por longitud de código)
        codigos_ordenados = sorted(PHONE_RULES.keys(), key=len, reverse=True)
        for code in codigos_ordenados:
            if self.entrada.startswith(code):
                self.country_code = code
                self.reglas = PHONE_RULES[code]
                resto = self.entrada[len(code):]
                # Extraer área específica si fue proporcionada
                if resto:
                    if "area_length" in self.reglas:
                        self.area_especifica = resto[:self.reglas["area_length"]]
                    elif "mobile_prefixes" in self.reglas:
                        # Para países con prefijos móviles predefinidos
                        for prefix in self.reglas["mobile_prefixes"]:
                            if resto.startswith(prefix):
                                self.area_especifica = prefix
                                break
                break
        if not self.country_code:
            paises = ', '.join([PHONE_RULES[c]['country'] for c in PHONE_RULES])
            raise ValueError(f" País no soportado.\nPaíses disponibles: {paises}")
    def _generar_area(self):
        """Genera código de área válido para el país"""
        if self.area_especifica:
            return self.area_especifica
        # Brasil - usar áreas válidas
        if self.country_code == "55" and "areas_validas" in self.reglas:
            return random.choice(self.reglas["areas_validas"])
        # México - usar áreas válidas
        if self.country_code == "52" and "areas_validas" in self.reglas:
            return random.choice(self.reglas["areas_validas"])
        # USA - evitar áreas restringidas
        if self.country_code == "1":
            area = f"{random.randint(2, 9)}{random.randint(0, 9)}{random.randint(0, 9)}"
            return area
        # Otros países con área
        if "area_length" in self.reglas:
            area_len = self.reglas["area_length"]
            return f"{random.randint(10**(area_len-1), 10**area_len - 1):0{area_len}d}"
        return ""
    def generar_numero(self):
        """Genera un número telefónico completo válido"""
        numero = None
        # BRASIL
        if self.country_code == "55":
            area = self._generar_area()
            subscriber = generar_subscriber(self.reglas["subscriber_length"])
            numero = f"{self.country_code}{area}{self.reglas['mobile_first_digit']}{subscriber}"
        # MÉXICO
        elif self.country_code == "52":
            area = self._generar_area()
            subscriber = generar_subscriber(self.reglas["subscriber_length"])
            numero = f"{self.country_code}{area}{self.reglas['mobile_first_digit']}{subscriber}"
        # ARGENTINA
        elif self.country_code == "54":
            if self.area_especifica and self.area_especifica in self.reglas["mobile_prefixes"]:
                prefix = self.area_especifica
            else:
                prefix = random.choice(self.reglas["mobile_prefixes"])
            subscriber = generar_subscriber(self.reglas["subscriber_length"])
            numero = f"{self.country_code}{prefix}{subscriber}"
        # COLOMBIA, VENEZUELA, PARAGUAY
        elif self.country_code in ["57", "58", "595"]:
            if self.area_especifica and self.area_especifica in self.reglas["mobile_prefixes"]:
                prefix = self.area_especifica
            else:
                prefix = random.choice(self.reglas["mobile_prefixes"])
            subscriber = generar_subscriber(self.reglas["subscriber_length"])
            numero = f"{self.country_code}{prefix}{subscriber}"
        # ESPAÑA, FRANCIA
        elif self.country_code in ["34", "33"]:
            prefix = random.choice(self.reglas["mobile_prefixes"])
            subscriber = generar_subscriber(self.reglas["subscriber_length"])
            numero = f"{self.country_code}{prefix}{subscriber}"
        # CHILE, ECUADOR, PERÚ, PORTUGAL, URUGUAY
        elif self.country_code in ["56", "593", "51", "351", "598"]:
            subscriber = generar_subscriber(self.reglas["subscriber_length"])
            numero = f"{self.country_code}{self.reglas['mobile_prefix']}{subscriber}"
        # ITALIA, REINO UNIDO, ALEMANIA, BOLIVIA
        elif self.country_code in ["39", "44", "49", "591"]:
            prefix = random.choice(self.reglas["mobile_prefixes"])
            subscriber = generar_subscriber(self.reglas["subscriber_length"])
            numero = f"{self.country_code}{prefix}{subscriber}"
        # ESTADOS UNIDOS
        elif self.country_code == "1":
            area = self._generar_area()
            subscriber = generar_subscriber(self.reglas["subscriber_length"])
            numero = f"{self.country_code}{area}{subscriber}"
        return numero
# =========================
# BUSCADOR WEB
# =========================
def buscar_en_url(url, texto_usuario, umbral=65):
    """
    Busca texto en una URL específica
    Retorna: (resultados, contenido_especial, debe_detener)
    """
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        r = requests.get(url, headers=headers, timeout=10)
        # Detener si encuentra mensajes de error
        if "no existe" in r.text.lower() or "incorrecto" in r.text.lower():
            print(f"\n Página inválida detectada: {url}")
            return None, None, True
        soup = BeautifulSoup(r.text, "html.parser")
        h3_tags = soup.find_all("h3")
        texto_normalizado = normalizar(texto_usuario)
        resultados = []
        # Buscar coincidencias en todos los h3
        for tag in h3_tags:
            contenido = tag.get_text().strip()
            contenido_normalizado = normalizar(contenido)
            score_parcial = fuzz.partial_ratio(texto_normalizado, contenido_normalizado)
            score_total = fuzz.ratio(texto_normalizado, contenido_normalizado)
            score_token = fuzz.token_sort_ratio(texto_normalizado, contenido_normalizado)
            score_final = max(score_parcial, score_total, score_token)
            if score_final >= umbral:
                resultados.append((score_final, contenido, url))
        resultados.sort(reverse=True, key=lambda x: x[0])
        # Capturar h3 con clase específica (contenido especial)
        h3_especial = soup.find("h3", class_="_9vd5 _9scb _9scr")
        contenido_especial = None
        if h3_especial:
            contenido_especial = h3_especial.get_text().strip()
            # Verificar que NO sea lo que el usuario está buscando
            if contenido_especial:
                contenido_esp_normalizado = normalizar(contenido_especial)
                score_especial = max(
                    fuzz.partial_ratio(texto_normalizado, contenido_esp_normalizado),
                    fuzz.ratio(texto_normalizado, contenido_esp_normalizado),
                    fuzz.token_sort_ratio(texto_normalizado, contenido_esp_normalizado)
                )
                # Si el contenido especial coincide mucho con lo buscado, no lo consideramos "especial"
                if score_especial >= umbral:
                    contenido_especial = None
        return resultados, contenido_especial, False
    except requests.exceptions.Timeout:
        print(f"  Timeout en {url}")
        return [], None, False
    except Exception as e:
        print(f"  Error en {url}: {e}")
        return [], None, False
# =========================
# PROGRAMA PRINCIPAL
# =========================
def main():
    print("""
╔═══════════════════════════════════════════════════════════╗
║   bucador web de usuarios de whatsapp por numeros movil   ║
║                                                           ║
╚═══════════════════════════════════════════════════════════╝""")
    
    # Solicitar URL base

    print("Github | DarkAMLC        YT | @DarkAMLC       IG | dark.amlc_\n")
    base_url = ("https://wa.me/").strip()
    
    if not base_url:
        print(" URL requerida")
        return
    
    # Asegurar que termina en /
    if not base_url.endswith('/'):
        base_url += '/'
    
    # Solicitar texto a buscar
    texto_buscar = input("\n Ingresa el texto a buscar: ").strip()
    if not texto_buscar:
        print(" Texto de búsqueda requerido")
        return
    
    # Solicitar código de país y área
    print("\n" + "="*60)
    print("Países soportados:")
    print("  América: AR(54), BR(55), CL(56), CO(57), EC(593), MX(52),")
    print("           PE(51), US(1), VE(58), UY(598), PY(595), BO(591)")
    print("  Europa:  ES(34), FR(33), IT(39), DE(49), PT(351), GB(44)")
    print("="*60)
    print("\nEjemplos:")
    print("  Brasil SP:     55 o 5511")
    print("  México CDMX:   52 o 5255")
    print("  España:        34")
    print("  Colombia:      57 o 57300")
    print("  USA New York:  1 o 1212")
    print()
    
    entrada_pais = input(" Código país [+ área opcional]: ").strip()
    if not entrada_pais:
        print(" Código de país requerido")
        return
    
    # Inicializar generador
    try:
        generador = GeneradorNumeros(entrada_pais)
        print(f"\n País: {generador.reglas['country']}")
        if generador.area_especifica:
            print(f" Área específica: {generador.area_especifica}")
        else:
            print(f" Área: Aleatoria")
    except ValueError as e:
        print(str(e))
        return
    
    # Configuración de archivos
    archivo_resultados = "resultados_encontrados.txt"
    archivo_especiales = "contenidos_especiales.txt"
    log_busquedas = LogBusquedas()
    
    # Estadísticas
    total_urls = 0
    total_encontrados = 0
    total_especiales = 0
    
    print(f"\n{'='*60}")
    print(" INICIANDO BÚSQUEDA...")
    print(f"{'='*60}\n")
    
    # Abrir archivos de salida
    with open(archivo_resultados, "w", encoding="utf-8") as f_resultados, \
         open(archivo_especiales, "w", encoding="utf-8") as f_especiales:
        
        # Escribir encabezados
        f_resultados.write(f"# Resultados de búsqueda para: {texto_buscar}\n")
        f_resultados.write(f"# Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f_resultados.write(f"# País: {generador.reglas['country']}\n\n")
        
        f_especiales.write(f"# Contenidos especiales (diferentes a '{texto_buscar}')\n")
        f_especiales.write(f"# Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        
        # Bucle principal
        while True:
            # Generar nuevo número
            numero = generador.generar_numero()
            url_actual = f"{base_url}{numero}"
            
            # Verificar si ya fue visitada
            if log_busquedas.ya_visitada(url_actual):
                print(f"  Saltando (ya visitada): {url_actual}")
                continue
            
            total_urls += 1
            print(f"\n [{total_urls}] Buscando en: {url_actual}")
            
            # Buscar en la URL
            resultados, contenido_especial, detener = buscar_en_url(url_actual, texto_buscar)
            
            # Detener si encontró página inválida
            if detener:
                log_busquedas.registrar(url_actual, "Página inválida - DETENIDO")
                break
            
            # Registrar visita
            log_busquedas.registrar(url_actual, f"{len(resultados) if resultados else 0} resultados")
            
            # Guardar resultados encontrados
            if resultados:
                total_encontrados += len(resultados)
                for score, texto, url in resultados:
                    linea = f"({score}%) → {texto}\n   URL: {url}\n\n"
                    print(f" ENCONTRADO ({score}%): {texto[:50]}...")
                    f_resultados.write(linea)
                    f_resultados.flush()
            
            # Guardar contenido especial (diferente al buscado)
            if contenido_especial:
                total_especiales += 1
                linea_especial = f"URL: {url_actual}\nContenido: {contenido_especial}\n{'-'*60}\n"
                print(f"  Contenido especial: {contenido_especial[:50]}...")
                f_especiales.write(linea_especial)
                f_especiales.flush()
            
            # Pausa para no sobrecargar el servidor
            time.sleep(1)
    
    # Resumen final
    print(f"\n{'='*60}")
    print(" BÚSQUEDA FINALIZADA")
    print(f"{'='*60}")
    print(f" URLs visitadas: {total_urls}")
    print(f" Coincidencias encontradas: {total_encontrados}")
    print(f"  Contenidos especiales: {total_especiales}")
    print(f"\n Archivos generados:")
    print(f"   - Resultados: {archivo_resultados}")
    print(f"   - Especiales: {archivo_especiales}")
    print(f"   - Log: {log_busquedas.archivo_log}")
    print()

# =========================
# EJECUCIÓN
# =========================
if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n  Búsqueda interrumpida por el usuario")
    except Exception as e:
        print(f"\n Error inesperado: {e}")

# =========================
# DEPENDENCIAS
# =========================
# pip install requests beautifulsoup4 rapidfuzz
