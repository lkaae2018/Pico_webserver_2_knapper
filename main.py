# For more details and step by step guide visit: Microcontrollerslab.com

# Forsøg på at importere 'usocket' (MicroPython) og fallback til standard 'socket' hvis ikke tilgængelig.
try:
    import usocket as socket
except:
    import socket

# Importér Pin til at styre LED og network til Wi-Fi (MicroPython API).
from machine import Pin
import network

# Ryd op i hukommelsen (garbage collection) - nyttigt på microcontrollere.
import gc
gc.collect()

# ====== KONFIGURATION - SKIFT DISSE TIL DIT NETVÆRK ======
ssid = 'ITEK 1st'
password = 'itekf25v'
# ========================================================

# Opret et WLAN-objekt som station (client), ikke access point.
station = network.WLAN(network.STA_IF)

# Aktivér station interfacet og forbind til Wi-Fi.
station.active(True)
station.connect(ssid, password)

# Vent indtil vi har forbindelse. (Blokerende loop.)
while station.isconnected() == False:
    pass

# Udskriv at forbindelsen lykkedes og vis IP-konfiguration.
print('Connection successful')
print(station.ifconfig())

# Initialisér LED-pin. På mange boards (fx Pico W) bruges 'LED' som navn.
led = Pin('LED', Pin.OUT)
led_state = "OFF"  # Variabel til visning på websiden (tekst)

# Funktion der returnerer HTML-siden som en streng. Viser LED-status og knapper.
def web_page():
    # HTML-strengen der sendes til browseren
    html = """<html>

<head>
    <!-- Gør siden skalerbar på telefoner og tablets -->
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <!-- Import af FontAwesome ikoner (bruges til pæne LED-pærer på siden) -->
    <link rel="stylesheet" href="https://use.fontawesome.com/releases/v5.7.2/css/all.css"
     integrity="sha384-fnmOCqbTlWIlj8LyTjo7mOUStjsKC4pOpQbqyi7RrhN7udi9RwhKkMHpvLbHG9Sr" crossorigin="anonymous">

    <style>
        /* Overordnet side-styling */
        html {
            font-family: Arial;            /* Skrifttype */
            display: inline-block;         /* Centreret indhold */
            margin: 0px auto;
            text-align: center;            /* Midterjuster tekst */
        }

        /* Standard knap-styling */
        .button {
            background-color: #ce1b0e;     /* Rød knapfarve */
            border: none;                  /* Ingen ramme */
            color: white;                  /* Hvid tekst */
            padding: 16px 40px;            /* Størrelse på knap */
            text-align: center;            /* Tekst i midten */
            text-decoration: none;         /* Ingen understregning */
            display: inline-block;
            font-size: 16px;               /* Tekststørrelse */
            margin: 4px 2px;               /* Luft omkring knappen */
            cursor: pointer;               /* Vis hånd-markør */
        }

        /* Sort version af knappen (LED OFF) */
        .button1 {
            background-color: #000000;
        }
    </style>
</head>

<body>
    <!-- Overskrift på websiden -->
    <h2>Raspberry Pi Pico Web Server</h2>

    <!-- Viser nuværende LED-status dynamisk fra Python-variablen led_state -->
    <p>LED state: <strong>""" + led_state + """</strong></p>

    <!-- Sektion for at tænde LED -->
    <p>
        <!-- Fyldt pære-ikon (ser ud som om den lyser), rød farve -->
        <i class="fas fa-lightbulb fa-3x" style="color:#c81919;"></i>

        <!-- Link der sender HTTP GET request /led_on
             Når du klikker på knappen, går Python-koden ind og tænder LED -->
        <a href=\"led_on\">
            <button class="button">LED ON</button>
        </a>
    </p>

    <!-- Sektion for at slukke LED -->
    <p>
        <!-- Tomt pære-ikon (ikke tændt), sort farve -->
        <i class="far fa-lightbulb fa-3x" style="color:#000000;"></i>

        <!-- Link der sender HTTP GET request /led_off
             Python-koden opfanger dette og slukker LED -->
        <a href=\"led_off\">
            <button class="button button1">LED OFF</button>
        </a>
    </p>
</body>

</html>"""
    return html



# Opret en TCP socket, bind til port 80 (HTTP) og begynd at lytte efter forbindelser.
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.bind(('', 80))
s.listen(5)  # Maks. 5 i køen

# Hovedløkke: accepter forbindelser og behandl simple GET-requests.
while True:
    try:
        # Accepter indkommende forbindelse (blokering indtil forbindelse).
        conn, addr = s.accept()
        # Sæt en timeout på recv så serveren ikke hænger for evigt.
        conn.settimeout(3.0)
        print('Received HTTP GET connection request from %s' % str(addr))

        # Læs op til 1024 bytes fra klienten (selve HTTP requesten).
        request = conn.recv(1024)
        # Fjern timeout (valgfrit) for efterfølgende send.
        conn.settimeout(None)
        request = str(request)
        print('GET Rquest Content = %s' % request)

        # Find om URL indeholder /led_on eller /led_off
        led_on = request.find('/led_on')
        led_off = request.find('/led_off')

        # Hvis '/led_on' findes på den forventede position (6) — opdater LED.
        # Bemærk: position 6 skyldes at request-strengen starter med "b'GET /..."
        if led_on == 6:
            print('LED ON -> GPIO25')
            led_state = "ON"
            led.on()   # Tænd LED

        # Hvis '/led_off' findes på den forventede position — sluk LED.
        if led_off == 6:
            print('LED OFF -> GPIO25')
            led_state = "OFF"
            led.off()  # Sluk LED

        # Generér HTML-siden (opdateret med ny led_state) og send HTTP-svar.
        response = web_page()
        conn.send('HTTP/1.1 200 OK\n')
        conn.send('Content-Type: text/html\n')
        conn.send('Connection: close\n\n')
        conn.sendall(response)
        conn.close()

    except OSError as e:
        # Hvis noget går galt (fx timeout eller netværksfejl), luk forbindelsen forsigtigt.
        try:
            conn.close()
        except:
            pass
        print('Connection closed')
