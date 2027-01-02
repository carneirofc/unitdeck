pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Blob.Kit as Kit

Kit.Dialog {
    id: chooser

    required property QtObject app
    readonly property QtObject art: app.art
    readonly property bool owned: art.owned.includes("cover")
    readonly property bool placing: art.draft.source !== undefined
    readonly property real room: (parent?.width ?? 0) - Kirigami.Units.gridUnit * 2
    readonly property real spread: Math.min(room, Kirigami.Units.gridUnit * 44) - Kirigami.Units.gridUnit * 2

    title: placing ? i18n("Place Your Picture") : i18n("Change Picture")
    padding: Kirigami.Units.gridUnit
    preferredWidth: spread + Kirigami.Units.gridUnit * 2
    maximumWidth: preferredWidth
    standardButtons: Kirigami.Dialog.NoButton
    onPlacingChanged: if (placing) {
        editor.show(art.draft.face);
        editor.forceActiveFocus(Qt.TabFocusReason);
    }
    onOpened: if (!placing) Array.from(choices.children).find(choice => choice.chosen)?.forceActiveFocus(Qt.PopupFocusReason)
    onClosed: if (placing) art.dropDraft()

    function pick(): void {
        picker.active = true;
        picker.item.open();
    }

    customFooterActions: [
        Kirigami.Action {
            objectName: "chooseFile"
            visible: !chooser.placing
            enabled: chooser.art.busy === ""
            text: chooser.owned ? i18n("Choose Another File…") : i18n("Choose a File…")
            icon.name: "document-open"
            onTriggered: chooser.pick()
        },
        Kirigami.Action {
            visible: !chooser.placing && chooser.art.cover === "own"
            text: i18n("Place It…")
            icon.name: "transform-move"
            onTriggered: chooser.art.adjustCover()
        },
        Kirigami.Action {
            visible: !chooser.placing
            text: i18n("Close")
            icon.name: "dialog-close"
            onTriggered: chooser.close()
        },
        Kirigami.Action {
            objectName: "useDraft"
            visible: chooser.placing
            text: i18n("Use This Picture")
            icon.name: "dialog-ok-apply"
            onTriggered: {
                chooser.art.useDraft(...editor.region);
                chooser.close();
            }
        },
        Kirigami.Action {
            visible: chooser.placing
            text: i18n("Back")
            icon.name: "go-previous"
            onTriggered: chooser.art.dropDraft()
        }
    ]

    component Choice: CoverChoice {
        Layout.fillWidth: true
        enabled: chooser.art.busy === ""
    }

    component Size: QQC2.ToolButton {
        display: QQC2.AbstractButton.IconOnly
        QQC2.ToolTip.text: text
        QQC2.ToolTip.visible: hovered || visualFocus
        QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
    }

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing

        Loader {
            id: picker
            active: false
            visible: false
            sourceComponent: PictureDialog {
                onAccepted: chooser.art.choose("cover", selectedFile)
            }
        }
        Kit.Notice {
            Layout.fillWidth: true
            type: Kirigami.MessageType.Error
            visible: text !== ""
            text: chooser.art.problem
        }
        GridLayout {
            id: choices
            visible: !chooser.placing
            columns: chooser.spread > Kirigami.Units.gridUnit * 26 ? 2 : 1
            columnSpacing: Kirigami.Units.largeSpacing
            rowSpacing: Kirigami.Units.largeSpacing
            uniformCellWidths: true
            Accessible.role: Accessible.Grouping
            Accessible.name: i18n("Cover")

            Repeater {
                model: chooser.art.decks
                delegate: Choice {
                    required property var modelData
                    readonly property bool matching: chooser.art.deck === modelData.id
                    objectName: "cover-" + modelData.id
                    text: modelData.name
                    note: matching ? i18n("goes with your deck") : ""
                    picture: modelData.pictures.cover[0]
                    chosen: chooser.art.cover === "deck:" + modelData.id || (matching && chooser.art.cover === "default")
                    onClicked: chooser.app.settings.setCover(matching ? "default" : "deck:" + modelData.id)
                }
            }
            Choice {
                objectName: "cover-own"
                text: i18n("Your picture")
                note: chooser.art.busy === "cover" ? i18n("Checking the picture…")
                    : chooser.owned ? "" : i18n("PNG, JPEG or WebP; or drop one on the cover")
                picture: chooser.art.ownCover
                emptyIcon: "document-open"
                chosen: chooser.art.cover === "own"
                onClicked: chooser.owned ? chooser.app.settings.setCover("own") : chooser.pick()
            }
            Choice {
                objectName: "cover-none"
                text: i18n("No picture")
                emptyIcon: "view-hidden"
                chosen: chooser.art.cover === "none"
                onClicked: chooser.app.settings.setCover("none")
            }
        }
        RowLayout {
            visible: chooser.placing
            QQC2.Label {
                Layout.fillWidth: true
                wrapMode: Text.Wrap
                text: i18n("Put the frame over what must stay visible. Drag it, or use the arrow keys; + and − change its size.")
            }
            Size { text: i18n("Smaller"); icon.name: "zoom-out"; onClicked: editor.grow(-0.06) }
            Size { text: i18n("Larger"); icon.name: "zoom-in"; onClicked: editor.grow(0.06) }
        }
        FocusFrame {
            id: editor
            objectName: "focusEditor"
            visible: chooser.placing
            Layout.fillWidth: true
            source: chooser.art.draft.source ?? ""
            aspect: chooser.art.draft.aspect ?? 3
        }
        Item {
            id: model
            visible: chooser.placing
            Layout.fillWidth: true
            implicitHeight: Math.ceil(sample.height * sample.scale)
            Accessible.ignored: true
            Loader {
                id: sample
                width: Kirigami.Units.gridUnit * 54
                scale: model.width / width
                transformOrigin: Item.TopLeft
                active: chooser.placing
                sourceComponent: Cover {
                    title: i18n("Dashboard")
                    subtitle: i18n("Nothing failed")
                    still: true
                    scene: Object.assign({}, chooser.art.draft, { face: editor.region, figure: editor.region })
                    Count { value: chooser.app.services.runningCount; label: i18n("Active"); focusPolicy: Qt.NoFocus; tone: "good" }
                    Count { value: chooser.app.services.customCount; label: i18n("Yours"); focusPolicy: Qt.NoFocus; suit: "yours" }
                    Count { value: chooser.app.services.totalCount; label: i18nc("every service", "All"); focusPolicy: Qt.NoFocus }
                }
            }
            MouseArea {
                anchors.fill: parent
                hoverEnabled: true
            }
        }
    }
}
