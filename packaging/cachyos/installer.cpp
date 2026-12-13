#include <QtWidgets>

static QString query(const QStringList &args) {
    QProcess proc;
    proc.start("/usr/bin/pacman", args);
    if (!proc.waitForFinished(15000) || proc.exitStatus()!=QProcess::NormalExit || proc.exitCode()!=0) return {};
    return QString::fromUtf8(proc.readAllStandardOutput()).trimmed();
}

int main(int argc, char **argv) {
    QApplication app(argc,argv);
    app.setWindowIcon(QIcon(":/icon.svg"));
    const bool sv=QLocale::system().language()==QLocale::Swedish;
    auto t=[sv](const char *s,const char *e){return QString::fromUtf8(sv?s:e);};
    QTemporaryDir tmp("/tmp/fjader-XXXXXXXX");
    const auto path=tmp.filePath("fjader-" FJADER_VERSION "-1-any.pkg.tar.zst");
    const QString target="fjader " FJADER_VERSION "-1";
    const bool valid=tmp.isValid() && QFile::copy(":/package",path) && query({"-Qp",path})==target;
    const auto current=query({"-Q","fjader"});
    const QString launch="/usr/bin/fjader";
    const bool installed=current==target && QFileInfo(launch).isExecutable();
    if(app.arguments().contains("--check")){
        return valid && !app.windowIcon().pixmap(64).isNull()?0:1;
    }
    if (!valid) {
        QMessageBox::critical(nullptr,"Fjäder",t("Paketet kunde inte läsas.","Cannot read the package."));
        return 1;
    }
    if (!current.isEmpty() && !installed && !current.startsWith("fjader ")) return 1;
    if (!current.isEmpty() && !installed) {
        QProcess cmp;
        cmp.start("/usr/bin/vercmp",{current.section(' ',1),target.section(' ',1)});
        if (!cmp.waitForFinished() || cmp.readAllStandardOutput().trimmed().toInt()>0) {
            QMessageBox::warning(nullptr,"Fjäder",t("Kontrollera installerad version före nedgradering.","Check the installed version before downgrading."));
            return 1;
        }
    }
    QDialog win;
    win.setWindowTitle(t("Installera Fjäder","Install Fjäder"));
    auto box=new QVBoxLayout(&win);
    box->setContentsMargins(26,24,26,22);
    box->setSpacing(14);
    auto top=new QHBoxLayout;
    auto icon=new QLabel;
    icon->setPixmap(app.windowIcon().pixmap(64));
    top->addWidget(icon);
    top->addSpacing(10);
    top->addWidget(new QLabel("<span style='font-size:20pt;font-weight:bold'>Fjäder</span><br>CachyOS · KDE Plasma"),1);
    box->addLayout(top);
    auto info=new QLabel;
    info->setWordWrap(true);
    info->setMinimumWidth(360);
    info->setText(installed ?
        t("Fjäder " FJADER_VERSION " är redan installerat.","Fjäder " FJADER_VERSION " is already installed.") :
        t("Installera Fjäder " FJADER_VERSION " och nödvändiga paket med pacman. Bekräfta i Konsole. Firefox eller LibreWolf behövs för att öppna webbappar.","Install Fjäder " FJADER_VERSION " and its dependencies with pacman. Confirm in Konsole. You need Firefox or LibreWolf to open web apps."));
    box->addWidget(info);
    auto buttons=new QDialogButtonBox;
    auto cancel=buttons->addButton(t("Avbryt","Cancel"),QDialogButtonBox::RejectRole);
    auto go=buttons->addButton(installed?t("Öppna Fjäder","Open Fjäder"):t("Installera","Install"), QDialogButtonBox::AcceptRole);
    go->setDefault(true);
    box->addWidget(buttons);
    QObject::connect(cancel,&QPushButton::clicked,&win,&QDialog::reject);
    QObject::connect(go,&QPushButton::clicked,&win,&QDialog::accept);
    if(app.arguments().contains("--test-ui")) QTimer::singleShot(100,cancel,&QPushButton::click);
    if(win.exec()!=QDialog::Accepted) return 0;
    if(installed) return QProcess::startDetached(launch,{})?0:1;
    QProcess terminal;
    terminal.start("/usr/bin/konsole",{"--separate","-e","/usr/bin/sudo","/usr/bin/pacman","-U",path});
    if(terminal.waitForFinished(-1) && query({"-Q","fjader"})==target && QFileInfo(launch).isExecutable()){
        if(QMessageBox::question(nullptr,"Fjäder",t("Installationen är klar. Öppna Fjäder?","Installation complete. Open Fjäder?"))==QMessageBox::Yes)
            return QProcess::startDetached(launch,{})?0:1;
        return 0;
    }
    QMessageBox::warning(nullptr,"Fjäder",t("Kontrollera att Konsole finns och att installationen slutfördes.","Check that Konsole is installed and installation was completed."));
    return 1;
}
