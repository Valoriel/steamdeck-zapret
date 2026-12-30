# Steam Deck Zapret

Графический аналог [Flowseal/zapret-discord-youtube](https://github.com/Flowseal/zapret-discord-youtube) 2.0.0 для Steam Deck / SteamOS.

Вместо Windows `winws2.exe` + WinDivert используются Linux `nfqws2` из [zapret2](https://github.com/bol-van/zapret2) v1.0.9 и `nftables`/NFQUEUE. Стратегии, списки, Lua и fake-payload перенесены из Flowseal 2.0.0.

Управление идёт из окна в Desktop Mode. Пока служба запущена, обход продолжает работать и в игровом режиме.

## Возможности

- включение, выключение, перезапуск и автозапуск
- 24 стратегии Flowseal: `general`, `ALT`…`ALT14`, `SIMPLE FAKE*`, `FAKE TLS AUTO*`, `EXP`
- Game Filter, IPSet Filter (`none` / `loaded` / `any`), YouTube WS
- пользовательские списки, обновление IPSet и hosts
- тест стратегий, диагностика, замена active fake

## Как перенести на Steam Deck

На Deck откройте Konsole в Desktop Mode и склонируйте репозиторий:

```bash
cd ~
git clone https://github.com/Valoriel/steamdeck-zapret.git
cd steamdeck-zapret
bash install.sh
```

Если `git` нет, поставьте его один раз:

```bash
sudo steamos-readonly disable
sudo pacman -S git
sudo steamos-readonly enable
```

## Установка на Steam Deck

1. Перейдите в Desktop Mode.
2. Задайте пароль sudo, если его ещё нет:

```bash
passwd
```

3. Склонируйте репозиторий или скопируйте эту папку на Deck и запустите установщик:

```bash
bash install.sh
```

Либо откройте ярлык `SteamDeck-Zapret-Install.desktop`.

4. Если нет `nftables`, один раз:

```bash
sudo steamos-readonly disable
sudo pacman -S nftables
sudo steamos-readonly enable
```

и снова выполните `install.sh`.

5. Откройте **Steam Deck Zapret** из меню приложений.

Установщик кладёт файлы в `~/.local/share/steamdeck-zapret` и не меняет rootfs, кроме systemd unit и polkit policy.

## После обновления SteamOS

Обновление системы может снять unit из `/etc/systemd/system`. Если служба пропала:

```bash
pkexec ~/.local/bin/steamdeck-zapret-helper install
```

## Проверка на устройстве

На Windows можно проверить конвертацию стратегий и GUI в mock-режиме. Живой обход проверяется только на Deck:

1. Включите Secure DNS в браузере.
2. Запустите приложение, нажмите **Включить**.
3. Откройте YouTube и Discord.
4. Если не работает, на вкладке **Стратегии** запустите тест и примените рабочий вариант.
5. Для игр включите Game Filter и при необходимости IPSet `loaded`.

## Разработка

```bash
python3 -m pip install -r requirements.txt
python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 -m backend status
python3 steamdeck-zapret.py
```

На Windows backend работает в mock-режиме без `nfqws2`.

Пересобрать стратегии из клона Flowseal:

```bash
python3 tools/convert_strategies.py /path/to/zapret-discord-youtube data/strategies
```

## Лицензии

- Сборка и стратегии Flowseal / zapret2: MIT
- Бинарник `nfqws2` скачивается из официального релиза bol-van/zapret2 и проверяется по SHA256
