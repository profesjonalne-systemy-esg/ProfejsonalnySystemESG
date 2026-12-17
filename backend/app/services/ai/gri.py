"""Wskaźniki GRI, których szukamy w dokumentach (US 4.3).

query: czego szukamy w wektorach (RAG), hint: co dokładnie ma znaleźć model i w jakich jednostkach.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Topic:
    code: str  # numer standardu, np. "GRI 302-1"
    pillar: str  # E, S albo G
    title: str
    query: str
    hint: str


TOPICS = [
    Topic(
        "GRI 302-1",
        "E",
        "Zużycie energii w organizacji",
        "zużycie energii elektrycznej kWh MWh GJ paliwa olej napędowy gaz faktura",
        "zużycie energii elektrycznej, cieplnej i paliw. Energię elektryczną podawaj w MWh "
        "(1 MWh = 1000 kWh), paliwa w litrach albo GJ.",
    ),
    Topic(
        "GRI 303-5",
        "E",
        "Zużycie wody",
        "zużycie wody m3 woda wodociąg pobór",
        "zużycie albo pobór wody, w m³.",
    ),
    Topic(
        "GRI 305-1",
        "E",
        "Bezpośrednie emisje gazów cieplarnianych (Zakres 1)",
        "emisja CO2 gazy cieplarniane tCO2e zakres 1 spalanie paliw",
        "emisje bezpośrednie (Zakres 1), w tCO2e.",
    ),
    Topic(
        "GRI 305-2",
        "E",
        "Pośrednie emisje gazów cieplarnianych (Zakres 2)",
        "emisja CO2 energia zakupiona tCO2e zakres 2",
        "emisje pośrednie z zakupionej energii (Zakres 2), w tCO2e.",
    ),
    Topic(
        "GRI 306-3",
        "E",
        "Wytworzone odpady",
        "odpady Mg tony karta przekazania odpadów gruz kod odpadu",
        "masa wytworzonych odpadów, w Mg (tonach).",
    ),
    Topic(
        "GRI 403-9",
        "S",
        "Urazy związane z pracą",
        "wypadki przy pracy BHP przepracowane godziny wypadki śmiertelne",
        "liczba wypadków przy pracy, wypadków śmiertelnych i przepracowanych godzin.",
    ),
    Topic(
        "GRI 405-1",
        "S",
        "Różnorodność pracowników i organów zarządczych",
        "zatrudnienie pracownicy kobiety mężczyźni etaty struktura wieku",
        "liczba pracowników ogółem i według płci.",
    ),
    Topic(
        "GRI 2-9",
        "G",
        "Struktura i skład organu zarządczego",
        "zarząd rada nadzorcza członkowie skład",
        "liczba członków zarządu i rady nadzorczej.",
    ),
    Topic(
        "GRI 205-3",
        "G",
        "Potwierdzone przypadki korupcji",
        "korupcja przypadki naruszenia etyka sygnaliści",
        "liczba potwierdzonych przypadków korupcji.",
    ),
]
