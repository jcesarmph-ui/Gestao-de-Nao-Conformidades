// Janela principal em QML (fase 0.7). Visual escolhido em 2026-11-24: maquete "Flet"
// (Material 3 escuro), com o claro na mesma ideia. Os dados vêm de `ponte` (ponte.py).
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ApplicationWindow {
    id: janela
    width: 1600; height: 900
    visible: true
    title: "Gestão de Não Conformidades — MG Centro de Serviços — versão " + ponte.versao
    color: cor.fundo
    font.family: "Segoe UI"
    font.pixelSize: 16

    property var cor: ponte.cores
    property int paginaAtual: 0

    RowLayout {
        anchors.fill: parent
        spacing: 0

        MenuLateral {
            Layout.fillHeight: true
            Layout.preferredWidth: 250
            cor: janela.cor
            atual: janela.paginaAtual
            onEscolheu: (numero) => {
                if (numero === 0) janela.paginaAtual = 0
                ponte.abrirPagina(numero)
            }
        }

        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.margins: 28
            spacing: 20

            // Cabeçalho: título e frase à esquerda; NOVA RNC, tema e modo à direita.
            RowLayout {
                Layout.fillWidth: true
                ColumnLayout {
                    spacing: 2
                    Text { text: "Painel"; color: cor.texto; font.pixelSize: 30; font.bold: true }
                    Text {
                        text: "Não conformidades, devoluções e ações corretivas"
                        color: cor.dica; font.pixelSize: 15
                    }
                }
                Item { Layout.fillWidth: true }
                BotaoPrincipal {
                    texto: "NOVA RNC"; cor: janela.cor
                    onClicado: ponte.novaRnc()
                }
                BotaoTema { cor: janela.cor; Layout.leftMargin: 12 }
                Rectangle {   // texto do modo: branco no fundo preto (padrão de todos)
                    color: "#000000"; radius: 2
                    implicitWidth: modo.implicitWidth + 12; implicitHeight: modo.implicitHeight + 6
                    Text { id: modo; anchors.centerIn: parent; text: "Modo edição"
                           color: "#ffffff"; font.pixelSize: 13 }
                }
            }

            PaginaPainel {
                Layout.fillWidth: true
                Layout.fillHeight: true
                cor: janela.cor
            }
        }
    }
}
