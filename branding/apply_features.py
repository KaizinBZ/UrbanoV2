#!/usr/bin/env python3
"""Translate visible Russian UI and add UrbanoRP diagnostics/live server status."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("project")
app = root / "app"
java_root = app / "src/main/java/com/brilliant/game"
res_root = app / "src/main/res"

# Exact interface strings only. Protocol identifiers, game data, comments and
# account/user content are left untouched.
translations = {
    "Ошибка запуска приложения": "Falha ao abrir o aplicativo",
    "Ошибка запуска установки кэша": "Falha ao iniciar a instalação do cache",
    "Ошибка инициализации интерфейса": "Falha ao carregar a interface",
    "Не удалось загрузить новости (проверь LauncherApi.getNewsInfo())": "Não foi possível carregar as novidades.",
    "Не удалось загрузить список серверов (проверь LauncherApi.getServersListInfo())": "Não foi possível carregar o status do servidor.",
    "Сначала задайте ник в настройках": "Defina seu nick nas configurações primeiro",
    "Ошибка при запуске игры": "Falha ao iniciar o jogo",
    "Нет браузера для открытия ссылки": "Nenhum navegador disponível para abrir o link",
    "Ошибка запуска обновления": "Falha ao iniciar a atualização",
    "Нет приложения для открытия ссылки": "Nenhum aplicativo disponível para abrir o link",
    "Настройки": "Configurações",
    "Приведите в порядок вашу игру": "Personalize seu jogo",
    "Имя_Фамилия": "Nome_Sobrenome",
    "Переустановить игру": "Reinstalar o jogo",
    "Следи за новостями": "Acompanhe as novidades",
    "Новости": "Novidades",
    "Наши сервера": "Nosso servidor",
    "Пополнить счёт": "Adicionar créditos",
    "ВЫБЕРИТЕ СЕРВЕР": "ESCOLHA O SERVIDOR",
    "Вернуться в меню": "Voltar ao menu",
    "Загрузка компонентов...": "Carregando componentes...",
    "Заголовок новости": "Título da novidade",
    "ОшибкаОшибкаОшибкаОшибка": "Erro",
    "0 л": "0 L",
    "0.00 GB из 0.00 GB / 0%": "0,00 GB de 0,00 GB / 0%",
    "%s из %s / %d%%": "%s de %s / %d%%",
    "%s из %s / 100%%": "%s de %s / 100%%",
    "1,06 GB из 1,39 GB / 50%": "1,06 GB de 1,39 GB / 50%",
    "ПРОВЕРКА ОБНОВЛЕНИЙ...": "VERIFICANDO ATUALIZAÇÕES...",
    "ЗАГРУЗКА ПРИЛОЖЕНИЯ...": "BAIXANDO O APLICATIVO...",
    "ЗАГРУЗКА: ": "BAIXANDO: ",
    "ЗАГРУЗКА ОБНОВЛЕНИЯ...": "BAIXANDO A ATUALIZAÇÃO...",
    "ЗАГРУЗКА APK ФАЙЛА...": "BAIXANDO O APK...",
    "ПОДГОТОВКА К УСТАНОВКЕ...": "PREPARANDO A INSTALAÇÃO...",
    "ОБНОВЛЕНИЕ ГОТОВО!": "ATUALIZAÇÃO PRONTA!",
    "ЗАГРУЗКА ЗАВЕРШЕНА!": "DOWNLOAD CONCLUÍDO!",
    "ОШИБКА УСТАНОВКИ": "ERRO NA INSTALAÇÃO",
    "Начало загрузки": "Iniciando o download",
    "Обновление не требуется": "Nenhuma atualização necessária",
    "Информация получена": "Informações recebidas",
    "Загрузка завершена": "Download concluído",
    "Сохранение информации о версии": "Salvando informações da versão",
    "Готово к установке": "Pronto para instalar",
    "УСТАНОВКА...": "INSTALANDO...",
    "ОБНОВЛЕНИЙ НЕ НАЙДЕНО": "NENHUMA ATUALIZAÇÃO ENCONTRADA",
    "УСТАНОВКА НЕ ТРЕБУЕТСЯ": "NÃO É NECESSÁRIO INSTALAR",
    "ВЕРСИЯ АКТУАЛЬНА": "VERSÃO ATUALIZADA",
    "ОШИБКА ОБНОВЛЕНИЯ": "ERRO NA ATUALIZAÇÃO",
    "ОШИБКА ЗАГРУЗКИ": "ERRO NO DOWNLOAD",
    "ПЕРЕУСТАНОВКА...": "REINSTALANDO...",
    "СКАЧИВАЮТСЯ ФАЙЛЫ: ": "BAIXANDO ARQUIVOS: ",
    "СКАЧИВАНИЕ ОБНОВЛЕННЫХ ФАЙЛОВ...": "BAIXANDO ARQUIVOS ATUALIZADOS...",
    "СКАЧИВАНИЕ ФАЙЛОВ ИГРЫ...": "BAIXANDO ARQUIVOS DO JOGO...",
    "РАСПАКОВКА ФАЙЛОВ...": "EXTRAINDO ARQUIVOS...",
    "ПЕРЕУСТАНОВКА ЗАВЕРШЕНА!": "REINSTALAÇÃO CONCLUÍDA!",
    "УСТАНОВКА ЗАВЕРШЕНА!": "INSTALAÇÃO CONCLUÍDA!",
    "ОШИБКА ПЕРЕУСТАНОВКИ": "ERRO NA REINSTALAÇÃO",
    "ОШИБКА": "ERRO",
    "ИДЁТ ЗАГРУЗКА ИГРЫ...": "CARREGANDO O JOGO...",
    "Установите смещение по оси X": "Defina o deslocamento no eixo X",
    "Установите смещение по оси Y": "Defina o deslocamento no eixo Y",
    "Установите смещение по оси Z": "Defina o deslocamento no eixo Z",
    "Установите размер": "Defina o tamanho",
    "Установите поворот X": "Defina a rotação X",
    "Установите поворот Y": "Defina a rotação Y",
    "Установите поворот Z": "Defina a rotação Z",
    "Установите поворот по оси Z": "Defina a rotação no eixo Z",
    "Место выхода": "Último local",
    "Ваш дом": "Sua casa",
    "Вокзал": "Estação",
    "Организация": "Organização",
    "Появиться на том месте, \\nгде вы были перед выходом": "Voltar ao local onde você estava ao sair",
    "Появиться в вашем купленном\\nили арендованном доме": "Aparecer na casa comprada ou alugada",
    "Появиться на вокзале": "Aparecer na estação",
    "Появиться в здании \\nорганизации": "Aparecer na sede da organização",
    "У вас нет\\nдома": "Você não tem\\ncasa",
    "Вы не состоите\\nв организации": "Você não faz parte de\\numa organização",
    "НАЧАТЬ ЗАПРАВКУ": "ABASTECER",
    "Укажите количество топлива": "Informe a quantidade de combustível",
    "Недостаточно средств": "Saldo insuficiente",
    "Автомобиль будет \\nзаправлен на:": "O veículo será abastecido em:",
    "Режим кастомизации": "Modo de personalização",
    "Влево/Вправо": "Esquerda/Direita",
    "Вверх/Вниз": "Cima/Baixo",
    "От себя / На себя": "Para longe / Para perto",
    "Поворот по оси X": "Rotação no eixo X",
    "Поворот по оси Y": "Rotação no eixo Y",
    "Поворот по оси Z": "Rotação no eixo Z",
    "Масштаб": "Escala",
    "Выйти": "Sair",
    "Сохранить": "Salvar",
    "АВТОРИЗАЦИЯ": "ENTRAR",
    "Выберите способ авторизации!": "Escolha como deseja entrar!",
    "Информация: если этот аккаунт является не вашим, то выйдите из игры и смените игровое имя на новое!  ": "Atenção: se esta conta não for sua, saia do jogo e troque o nick por um novo.",
    "Выберите способ авторизации:": "Escolha como deseja entrar:",
    "Скоро будет доступно:": "Em breve:",
    "Вернуться": "Voltar",
    "Автовход": "Entrada automática",
    "Играть": "Jogar",
    "При активации переключателя автовхода, система запомнит ваши данные и авторзизует Вас автоматически, без ввода данных.\\10\\10Активация автовхода работает в течении 15 минут после от": "Ao ativar a entrada automática, seus dados ficam salvos e você entra sem digitá-los.\\n\\nA opção permanece ativa por até 15 minutos após sair.",
    "Закрыть": "Fechar",
    "Выбранный номер будет отправлен\\nв ваш инвентарь": "O número escolhido será enviado\\npara o seu inventário",
    "Формат номера": "Formato do número",
    "Разрешенные символы": "Caracteres permitidos",
    "Итого:": "Total:",
    "Повторить": "Tentar novamente",
    "Купить": "Comprar",
    "Выберите страну": "Escolha o país",
    "Стоимость услуг": "Preço do serviço",
    "Появится на том месте, \\nгде вы были перед выходом": "Volta ao local onde você estava ao sair",
    "У вас нет \\nдома": "Você não tem casa",
    "Диалог": "Diálogo",
    "Нажмите для ввода": "Toque para digitar",
    "Войти": "Entrar",
    "Отмена": "Cancelar",
    "Начать игру": "Começar a jogar",
    "КЕМ ВЫ БУДЕТЕ?": "QUEM VOCÊ VAI SER?",
    "продолжить": "continuar",
    "РЕГИСТРАЦИЯ": "CADASTRO",
    "• Пароль должен состоять от 6 до 16 символов\\10\\10• Пароль чувствителен к регистру": "• A senha deve ter de 6 a 16 caracteres\\n\\n• A senha diferencia maiúsculas de minúsculas",
    "Выберите способ регистрации:": "Escolha como deseja se cadastrar:",
    "Почта (необязательно)": "E-mail (opcional)",
    "Пароль": "Senha",
    "зарегистрироваться": "cadastrar",
    "Поиск игрока": "Buscar jogador",
    "Игровой ник": "Nick do jogador",
    "Уровень": "Nível",
    "Пинг": "Ping",
    "Сгенерируйте номер": "Gere um número",
    "Неверный формат номера": "Formato de número inválido",
    "Укажите регион": "Informe a região",
    "У вас не достаточно денег для покупки номера": "Você não tem saldo suficiente para comprar o número",
    "Вы используете некорректные символы": "Você usou caracteres inválidos",
    "Вы успешно купили номер!": "Número comprado com sucesso!",
    "У вас нет транспорта для установки номера": "Você não tem um veículo para instalar o número",
    "Недостаточно средств для покупки номера": "Saldo insuficiente para comprar o número",
    "Неверный формат номера или региона": "Formato do número ou região inválido",
    "Не удалось купить номер": "Não foi possível comprar o número",
    "свой номер и регион": "seu número e região",
    "Кастомный номер\\t\\t\\t\\t <font color='#FFDA44'>₽ ": "Número personalizado\\t\\t\\t\\t <font color='#FFDA44'>R$ ",
    "Случайный номер\\t\\t\\t\\t <font color='#6BFF73'>₽ ": "Número aleatório\\t\\t\\t\\t <font color='#6BFF73'>R$ ",
    "Недоступно": "Indisponível",
    "Ошибка системы": "Erro do sistema",
    "Произошла неизвестная ошибка": "Ocorreu um erro desconhecido",
    "Пароли не совпадают": "As senhas não coincidem",
    "Добро пожаловать!": "Boas-vindas!",
    "Функция временно недоступна": "Esta função está temporariamente indisponível",
    "Введите пароль": "Digite a senha",
    "Длина пароля должна быть не менее 6 символов": "A senha deve ter pelo menos 6 caracteres",
    "Повторите пароль": "Digite a senha novamente",
    "Кастомный": "Personalizado",
    "Неверный формат номера или региона": "Formato do número ou região inválido",
    "Ваш ник-нейм. ": "Seu nick. ",
    "(пример: Name_Surname)": "(exemplo: Nome_Sobrenome)",
    "Заправочная станция": "Posto de combustível",
    "Введите кол-во топлива": "Informe a quantidade de combustível",
    "ПОЛНЫЙ": "CHEIO",
    "Вместимость вашего бака": "Capacidade do tanque",
    "Стоимость заправки": "Custo do abastecimento",
    "Покупка гос.номера": "Comprar placa",
    "Номерные знаки\\t\\t\\t\\t <font color='#6BFF73'>₽ 5,000</font>": "Placa\\t\\t\\t\\t <font color='#6BFF73'>R$ 5.000</font>",
    "Прокрут номера\\t\\t <font color='#6BFF73'>₽ 1,500</font>": "Sortear placa\\t\\t <font color='#6BFF73'>R$ 1.500</font>",
}

# Translate literal UI content in Java/Kotlin/resources. Use exact phrase
# replacements and preserve source encoding/line endings as UTF-8.
for path in java_root.rglob("*"):
    if path.suffix not in {".java", ".kt"}:
        continue
    text = path.read_text(encoding="utf-8-sig")
    for old, new in translations.items():
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8")

for path in res_root.rglob("*.xml"):
    text = path.read_text(encoding="utf-8-sig")
    for old, new in translations.items():
        # Android XML uses escaped numeric linebreaks in some strings; preserve
        # XML entities/newline escapes while replacing labels.
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8")

# Use the Latin keyboard by default; retain language cycling for players who
# deliberately need the Russian layout.
keyboard = java_root / "ui/hud/Keyboard.java"
kt = keyboard.read_text(encoding="utf-8-sig")
kt = kt.replace("private KeyboardLanguage mLanguage = KeyboardLanguage.RU;", "private KeyboardLanguage mLanguage = KeyboardLanguage.EN;")
keyboard.write_text(kt, encoding="utf-8")

# Replace the remote server catalogue (which listed unrelated stale servers)
# with our server; the online count is populated from the live SA-MP UDP query.
loader = java_root / "launcher/web/ContentLoader.java"
text = loader.read_text(encoding="utf-8-sig")
start = text.index("    private static void loadServers(Callback callback) {")
end = text.index("    private static String fetch(String urlString)", start)
new_method = '''    private static void loadServers(Callback callback) {
        executor.execute(() -> {
            Lists.slist.clear();
            Lists.slist.add(new Servers("179.198.105.167", 7101, "Urbano City", -1, 50));
            mainHandler.post(() -> callback.onServersLoaded(true));
        });
    }

'''
text = text[:start] + new_method + text[end:]
loader.write_text(text, encoding="utf-8")

model = java_root / "launcher/model/Servers.java"
model_text = model.read_text(encoding="utf-8-sig")
model_text = model_text.replace("private final int online;", "private int online;")
model_text = model_text.replace("private final int maxOnline;", "private int maxOnline;")
model_text = model_text.replace("    public int getMaxOnline() {\n        return maxOnline;\n    }", "    public int getMaxOnline() {\n        return maxOnline;\n    }\n\n    public void setOnline(int online) { this.online = online; }\n\n    public void setMaxOnline(int maxOnline) { this.maxOnline = maxOnline; }")
model.write_text(model_text, encoding="utf-8")

adapter = java_root / "launcher/adapter/ServersAdapter.java"
ad = adapter.read_text(encoding="utf-8-sig")
ad = ad.replace("holder.onlineText.setText(String.valueOf(server.getOnline()));", "holder.onlineText.setText(server.getOnline() < 0 ? \"—\" : String.valueOf(server.getOnline()));")
adapter.write_text(ad, encoding="utf-8")

query = java_root / "launcher/web/ServerStatusQuery.java"
query.write_text('''package com.brilliant.game.launcher.web;

import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.InetAddress;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;

/** SA-MP 0.3.x info query. Returns null on timeout or malformed replies. */
public final class ServerStatusQuery {
    public static final class Result {
        public final int players;
        public final int maxPlayers;
        Result(int players, int maxPlayers) { this.players = players; this.maxPlayers = maxPlayers; }
    }
    private ServerStatusQuery() {}

    public static Result query(String address, int port) {
        try (DatagramSocket socket = new DatagramSocket()) {
            socket.setSoTimeout(2500);
            byte[] ip = InetAddress.getByName(address).getAddress();
            if (ip.length != 4 || port < 1 || port > 65535) return null;
            byte[] request = new byte[] {'S','A','M','P', ip[0], ip[1], ip[2], ip[3], (byte)(port & 0xff), (byte)((port >> 8) & 0xff), 'i'};
            socket.send(new DatagramPacket(request, request.length, InetAddress.getByName(address), port));
            byte[] data = new byte[2048];
            DatagramPacket response = new DatagramPacket(data, data.length);
            socket.receive(response);
            int len = response.getLength();
            int off = response.getOffset();
            if (len < 11 || data[off] != 'i') return null;
            int players = u16(data, off + 2);
            int max = u16(data, off + 4);
            if (max < 1 || max > 10000 || players > max) return null;
            // Validate that the remaining name/mode/language fields are well-formed.
            int pos = off + 6;
            for (int field = 0; field < 3; field++) {
                if (pos + 4 > off + len) return null;
                long size = u32(data, pos);
                pos += 4;
                if (size > off + len - pos) return null;
                pos += (int) size;
            }
            return new Result(players, max);
        } catch (Exception ignored) {
            return null;
        }
    }

    private static int u16(byte[] d, int i) { return (d[i] & 255) | ((d[i + 1] & 255) << 8); }
    private static long u32(byte[] d, int i) { return (d[i] & 255L) | ((d[i + 1] & 255L) << 8) | ((d[i + 2] & 255L) << 16) | ((d[i + 3] & 255L) << 24); }
}
''', encoding="utf-8")

home = java_root / "launcher/activities/HomeActivity.java"
h = home.read_text(encoding="utf-8-sig")
h = h.replace("import com.google.firebase.analytics.FirebaseAnalytics;", "import com.google.firebase.analytics.FirebaseAnalytics;\nimport com.brilliant.game.launcher.model.Lists;\nimport com.brilliant.game.launcher.model.Servers;\nimport com.brilliant.game.launcher.web.ServerStatusQuery;\nimport java.util.concurrent.ExecutorService;\nimport java.util.concurrent.Executors;")
h = h.replace("    private FirebaseAnalytics mFirebaseAnalytics;", "    private FirebaseAnalytics mFirebaseAnalytics;\n    private final ExecutorService serverQueryExecutor = Executors.newSingleThreadExecutor();\n    private final Runnable serverRefreshRunnable = new Runnable() {\n        @Override public void run() { refreshServerStatus(); handler.postDelayed(this, 15000); }\n    };")
h = h.replace("                    if (serversAdapter != null) serversAdapter.notifyDataSetChanged();\n                    if (!success) Log.w(TAG, \"Não foi possível carregar o status do servidor.\");", "                    if (serversAdapter != null) serversAdapter.notifyDataSetChanged();\n                    if (success) { refreshServerStatus(); handler.removeCallbacks(serverRefreshRunnable); handler.postDelayed(serverRefreshRunnable, 15000); }\n                    if (!success) Log.w(TAG, \"Não foi possível carregar o status do servidor.\");")
insert = '''
    private void refreshServerStatus() {
        if (isFinishing() || isDestroyed() || Lists.slist.isEmpty()) return;
        Servers server = Lists.slist.get(0);
        serverQueryExecutor.execute(() -> {
            ServerStatusQuery.Result status = ServerStatusQuery.query(server.getIP(), server.getPort());
            runOnUiThread(() -> {
                if (isFinishing() || isDestroyed()) return;
                if (status == null) {
                    server.setOnline(-1); // no reply: never show a stale/guessed player count
                } else {
                    server.setOnline(status.players);
                    server.setMaxOnline(status.maxPlayers);
                }
                if (serversAdapter != null) serversAdapter.notifyDataSetChanged();
            });
        });
    }

'''
anchor = "    private boolean isCacheInstalled() {"
if "private void refreshServerStatus()" not in h:
    h = h.replace(anchor, insert + anchor, 1)
h = h.replace("        try {\n            handler.removeCallbacksAndMessages(null);", "        try {\n            handler.removeCallbacksAndMessages(null);\n            serverQueryExecutor.shutdownNow();", 1)
home.write_text(h, encoding="utf-8")

# Make cache verification durable and include successful save location in the UI/log.
load_game = java_root / "launcher/activities/LoadGameActivity.java"
lg = load_game.read_text(encoding="utf-8-sig")
lg = lg.replace('currentFileText.setText("СКАЧИВАЮТСЯ ФАЙЛЫ: ");', 'currentFileText.setText("BAIXANDO ARQUIVOS: ");')
lg = lg.replace('currentFileText.setText("INSTALAÇÃO CONCLUÍDA!");', 'currentFileText.setText("CACHE SALVO E CONFERIDO!");')
lg = lg.replace('Log.d("FirebaseAnalytics", "Install completed: " + (success ? "success" : "failed") + ", reinstall: " + isReinstall);', 'Log.d("FirebaseAnalytics", "Install completed: " + (success ? "success" : "failed") + ", reinstall: " + isReinstall);')
old = '''        private boolean createVersionFile() {
            File versionFile = new File(appFilesDir, "version.txt"), temp = new File(appFilesDir, "version.txt.tmp");
            try (FileWriter writer = new FileWriter(temp, false)) {
                writer.write(VERSION); writer.flush();
                if (versionFile.exists() && !versionFile.delete()) return false;
                return temp.renameTo(versionFile);
            } catch (Exception e) { errorMessage = "Cache marker write failed"; return false; }
        }'''
new = '''        private boolean createVersionFile() {
            File versionFile = new File(appFilesDir, "version.txt"), temp = new File(appFilesDir, "version.txt.tmp");
            try (FileOutputStream output = new FileOutputStream(temp, false)) {
                output.write(VERSION.getBytes(java.nio.charset.StandardCharsets.UTF_8));
                output.flush();
                output.getFD().sync();
                if (versionFile.exists() && !versionFile.delete()) return false;
                if (!temp.renameTo(versionFile)) return false;
                String saved = new String(java.nio.file.Files.readAllBytes(versionFile.toPath()), java.nio.charset.StandardCharsets.UTF_8).trim();
                boolean persisted = VERSION.equals(saved) && versionFile.isFile() && versionFile.length() == VERSION.length();
                Log.i("CacheInstall", "Cache marker persisted=" + persisted + " path=" + versionFile.getAbsolutePath());
                return persisted;
            } catch (Exception e) { errorMessage = "Falha ao salvar o marcador do cache"; Log.e("CacheInstall", errorMessage, e); return false; }
        }'''
if old in lg:
    lg = lg.replace(old, new)
else:
    print('WARNING: createVersionFile exact text mismatch; leaving existing implementation')
# Log the destination and required game-data verification immediately before success.
lg = lg.replace('''                deleteRecursively(stageDir);
                if (cacheZipFile.exists()) cacheZipFile.delete();
                publishProgress(100, CACHE_SIZE, CACHE_SIZE);''', '''                Log.i("CacheInstall", "Validated game data in " + appFilesDir.getAbsolutePath() + " (gta.dat=" + new File(appFilesDir, "data/gta.dat").length() + " bytes, gta3.img=" + new File(appFilesDir, "texdb/gta3.img").length() + " bytes)");
                deleteRecursively(stageDir);
                if (cacheZipFile.exists()) cacheZipFile.delete();
                publishProgress(100, CACHE_SIZE, CACHE_SIZE);''',1)
lg = lg.replace('currentFileText.setText("ПЕРЕINSTALANDO...");', 'currentFileText.setText("REINSTALANDO...");')
load_game.write_text(lg, encoding="utf-8")

# Fuel quantity is shown in liters, not the original Russian unit suffix.
speedometer = java_root / "ui/hud/Speedometr.java"
sp_text = speedometer.read_text(encoding="utf-8-sig").replace(' + " л"', ' + " L"')
speedometer.write_text(sp_text, encoding="utf-8")

# Add an on-device crash/cache diagnostic report button to Settings.
settings = java_root / "launcher/activities/SettingsActivity.java"
st = settings.read_text(encoding="utf-8-sig")
st = st.replace("import android.content.Intent;", "import android.content.Intent;\nimport android.content.ClipData;\nimport androidx.core.content.FileProvider;")
st = st.replace("import java.io.File;", "import java.io.File;\nimport java.io.BufferedReader;\nimport java.io.FileInputStream;\nimport java.io.InputStreamReader;\nimport java.io.FileOutputStream;\nimport java.nio.charset.StandardCharsets;\nimport java.text.SimpleDateFormat;\nimport java.util.Date;\nimport java.util.Locale;")
st = st.replace("    private Button reinstallButton;", "    private Button reinstallButton;\n    private Button crashReportButton;")
st = st.replace("        reinstallButton = findViewById(R.id.brp_launcher_reinstall);", "        reinstallButton = findViewById(R.id.brp_launcher_reinstall);\n        crashReportButton = findViewById(R.id.brp_launcher_crash_report);")
listen_anchor = '''        telegramButton.setOnClickListener(new View.OnClickListener() {'''
listener = '''        crashReportButton.setOnClickListener(v -> createAndShareDiagnosticReport());

'''
st = st.replace(listen_anchor, listener + listen_anchor, 1)
methods = r'''
    private void createAndShareDiagnosticReport() {
        Toast.makeText(this, "Gerando registro de diagnóstico...", Toast.LENGTH_SHORT).show();
        new Thread(() -> {
            try {
                File appFiles = getExternalFilesDir(null);
                if (appFiles == null) throw new IOException("Armazenamento do app indisponível");
                File reports = new File(appFiles, "reports");
                if (!reports.isDirectory() && !reports.mkdirs()) throw new IOException("Não foi possível criar a pasta de relatórios");
                File report = new File(reports, "UrbanoRP-diagnostico-crash.txt");
                StringBuilder out = new StringBuilder();
                out.append("UrbanoRP — Relatório de diagnóstico\n");
                out.append("Data: ").append(new SimpleDateFormat("yyyy-MM-dd HH:mm:ss z", Locale.getDefault()).format(new Date())).append("\n");
                out.append("App: ").append(getPackageName()).append("\n");
                out.append("Android: ").append(android.os.Build.VERSION.RELEASE).append(" (API ").append(android.os.Build.VERSION.SDK_INT).append(")\n");
                out.append("Pasta de dados do app: ").append(appFiles.getAbsolutePath()).append("\n\n");
                File marker = new File(appFiles, "version.txt");
                out.append("Cache salvo: ").append(marker.isFile()).append("\n");
                if (marker.isFile()) out.append("Versão do cache: ").append(readSmallFile(marker, 4096).trim()).append("\n");
                appendFileInfo(out, new File(appFiles, "data/gta.dat"));
                appendFileInfo(out, new File(appFiles, "texdb/gta3.img"));
                appendFileInfo(out, new File(appFiles, "SAMP/settings.ini"));

                File parent = appFiles.getParentFile();
                File[] candidates = new File[] {
                    new File(appFiles, "crashhandler/crash.log"), new File(appFiles, "crash.log"),
                    new File(appFiles, "crash_log.txt"), new File(appFiles, "log.txt"),
                    new File(appFiles, "SAMP/crash_log.txt"),
                    parent == null ? new File(appFiles, "__none__") : new File(parent, "crashhandler/crash.log"),
                    new File(android.os.Environment.getExternalStorageDirectory(), "GOLDRP/crashhandler/crash.log")
                };
                out.append("\n=== Arquivos de log encontrados ===\n");
                for (File candidate : candidates) {
                    if (!candidate.isFile()) continue;
                    out.append("\n--- ").append(candidate.getAbsolutePath()).append(" (").append(candidate.length()).append(" bytes) ---\n");
                    out.append(readSmallFile(candidate, 512 * 1024)).append("\n");
                }
                out.append("\n=== Logcat recente (até 800 linhas) ===\n");
                try {
                    Process process = new ProcessBuilder("logcat", "-d", "-t", "800").redirectErrorStream(true).start();
                    try (BufferedReader reader = new BufferedReader(new InputStreamReader(process.getInputStream(), StandardCharsets.UTF_8))) {
                        String line; int kept = 0;
                        while ((line = reader.readLine()) != null && kept++ < 800) out.append(line).append("\n");
                    }
                    process.waitFor();
                } catch (Exception logcatError) {
                    out.append("Não foi possível ler o logcat: ").append(logcatError.getClass().getSimpleName()).append("\n");
                }
                try (FileOutputStream fos = new FileOutputStream(report, false)) {
                    fos.write(out.toString().getBytes(StandardCharsets.UTF_8)); fos.flush(); fos.getFD().sync();
                }
                Uri uri = FileProvider.getUriForFile(this, getPackageName() + ".fileprovider", report);
                Intent share = new Intent(Intent.ACTION_SEND);
                share.setType("text/plain");
                share.putExtra(Intent.EXTRA_SUBJECT, "Relatório de diagnóstico UrbanoRP");
                share.putExtra(Intent.EXTRA_TEXT, "Registro do Urbano City anexado. Confira se o relatório inclui dados pessoais antes de compartilhar.");
                share.putExtra(Intent.EXTRA_STREAM, uri);
                share.setClipData(ClipData.newUri(getContentResolver(), report.getName(), uri));
                share.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                runOnUiThread(() -> {
                    Toast.makeText(this, "Relatório salvo em " + report.getAbsolutePath(), Toast.LENGTH_LONG).show();
                    startActivity(Intent.createChooser(share, "Compartilhar relatório de diagnóstico"));
                });
            } catch (Exception e) {
                Log.e(TAG, "Falha ao gerar relatório de crash", e);
                runOnUiThread(() -> Toast.makeText(this, "Não foi possível gerar o relatório: " + e.getClass().getSimpleName(), Toast.LENGTH_LONG).show());
            }
        }, "urbanorp-crash-report").start();
    }

    private void appendFileInfo(StringBuilder out, File file) {
        out.append(file.getName()).append(": existe=").append(file.isFile()).append(", tamanho=").append(file.isFile() ? file.length() : 0).append(" bytes\n");
    }

    private String readSmallFile(File file, int limit) {
        StringBuilder result = new StringBuilder();
        try (FileInputStream in = new FileInputStream(file)) {
            byte[] buffer = new byte[8192]; int count, total = 0;
            while ((count = in.read(buffer)) != -1 && total < limit) {
                int take = Math.min(count, limit - total);
                result.append(new String(buffer, 0, take, StandardCharsets.UTF_8)); total += take;
            }
            if (file.length() > limit) result.append("\n[arquivo truncado para o relatório]");
        } catch (Exception e) { return "[não foi possível ler: " + e.getClass().getSimpleName() + "]"; }
        return result.toString();
    }
'''
anchor = "    private void openLink(String url) {"
if "private void createAndShareDiagnosticReport()" not in st:
    st = st.replace(anchor, methods + "\n" + anchor, 1)
settings.write_text(st, encoding="utf-8")

# Button uses the existing settings-button theme and resides inside the scroll area.
layout = res_root / "layout/activity_settings.xml"
xml = layout.read_text(encoding="utf-8-sig")
anchor = '''            <TextView android:textSize="17dp"'''
button = '''            <Button
                android:id="@+id/brp_launcher_crash_report"
                android:layout_width="@dimen/_250sdp"
                android:layout_height="@dimen/_35sdp"
                android:layout_marginTop="@dimen/_10sdp"
                android:background="@drawable/ic_settings_btn_2"
                android:fontFamily="@font/montserrat_bold"
                android:text="Gerar registro de crash"
                android:textAllCaps="false"
                android:textColor="#D1D1D1" />

'''
if "brp_launcher_crash_report" not in xml:
    if anchor not in xml: raise SystemExit("Settings layout insertion anchor not found")
    xml = xml.replace(anchor, button + anchor, 1)
layout.write_text(xml, encoding="utf-8")

print("Applied Portuguese UI, live SA-MP status, persisted-cache checks, and crash report button")
