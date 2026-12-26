# MiTransfer 0.1.0

Пробная утилита для переноса текстовых заметок из Xiaomi Cloud в Samsung Notes через USB. Рассчитана на Windows, Xiaomi Mi 10 с MIUI Global 12.0.7 и Galaxy S25.

[Инструкция](Инструкция.txt) · [Скачать сборку Windows](https://github.com/gerasimenkoab/MiTransfer/releases/download/v0.1.0/MiTransfer.zip)

1. Загрузите папку Xiaomi как распакованное расширение Chrome или Edge. Откройте заметки в [Xiaomi Cloud](https://i.mi.com/) и запустите расширение.
2. Сверьте число записей в JSON с количеством заметок на телефоне. Храните незашифрованную копию вне репозитория.
3. Подключите Samsung с отладкой по USB. Для работы нужны [Android Platform-Tools](https://developer.android.com/tools/releases/platform-tools).
4. Откройте все заметки в Samsung Notes и выполните пробу одной записи. Проверьте текст и сохранение перед массовым запуском.

## Ограничения

Проверено на 300 синтетических записях с имитацией облака и телефона. На реальном Galaxy S25 и в Xiaomi Cloud версия ещё не проверена. Внутренний интерфейс облака и экраны Samsung Notes могут измениться. Программа отслеживает возврат к списку, но не проверяет содержимое базы Samsung. Сохраняйте оригиналы до ручной сверки.

## Запуск из исходников и сборка

Для запуска нужен Python 3.11 с Tk. Поместите platform-tools рядом с transfer.py или добавьте adb в PATH.

~~~powershell
python transfer.py
~~~

Для сборки Windows в отдельном окружении с PyInstaller выполните следующую команду.

~~~powershell
python -m PyInstaller --onefile --windowed --name MiTransfer transfer.py
~~~

Файл появится в dist. В архив релиза также входят папка Xiaomi, исходник transfer.py и инструкция.
