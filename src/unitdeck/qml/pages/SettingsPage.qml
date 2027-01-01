pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kirigamiaddons.formcard as FormCard
import Blob.Kit as Kit
import "../components"

// KDE-style preferences: FormCard sections, applied live (no OK/Apply for simple prefs).
// Each control reads the controller and writes back through a setter slot that validates;
// a rejected value shows as the field's status message.
FormCard.FormCardPage {
    id: page

    readonly property QtObject app: applicationWindow().app
    readonly property QtObject settings: app.settings

    title: i18n("Settings")
    background: null
    header: Kit.PageHeader {}

    readonly property QtObject art: app.art

    function pick(slot: string): void {
        picker.slot = slot;
        picker.active = true;
        picker.item.open();
    }

    Loader {
        id: picker
        property string slot: ""
        active: false
        visible: false
        sourceComponent: PictureDialog {
            onAccepted: page.art.choose(picker.slot, selectedFile)
        }
    }

    component Picture: PictureChoice {
        gallery: page.art
        onPicking: if (slot !== "cover") page.pick(slot)
    }

    FormCard.FormHeader { maximumWidth: Kirigami.Units.gridUnit * 40; title: i18n("Appearance") }
    Kit.FormCard {
        ColumnLayout {
            Layout.fillWidth: true
            Layout.margins: Kirigami.Units.largeSpacing * 1.5
            spacing: Kirigami.Units.largeSpacing
            QQC2.Label { text: i18n("Deck") }
            GridLayout {
                id: choices
                Layout.fillWidth: true
                readonly property int fitting: Math.max(2, Math.floor(width / (Kirigami.Units.gridUnit * 11)))
                columns: fitting > 2 && page.art.decks.length % fitting === 1 ? fitting - 1 : fitting
                columnSpacing: Kirigami.Units.largeSpacing
                rowSpacing: Kirigami.Units.largeSpacing
                uniformCellWidths: true
                Accessible.role: Accessible.Grouping
                Accessible.name: i18n("Deck")
                Repeater {
                    model: page.art.decks
                    delegate: DeckChoice {
                        required property var modelData
                        objectName: "deck-" + modelData.id
                        Layout.fillWidth: true
                        deck: modelData
                        chosen: page.art.deck === modelData.id
                        onClicked: page.settings.setDeck(modelData.id)
                    }
                }
            }
        }
        FormCard.FormDelegateSeparator {}
        FormCard.FormComboBoxDelegate {
            objectName: "colours"
            text: i18n("Colours")
            description: i18n("The deck's own follow your light or dark desktop too.")
            displayMode: FormCard.FormComboBoxDelegate.ComboBox
            textRole: "text"
            valueRole: "value"
            model: [
                { value: "unitdeck", text: i18n("From the deck") },
                { value: "plasma", text: i18n("From Plasma") }
            ]
            currentIndex: page.settings.colours === "plasma" ? 1 : 0
            onActivated: page.settings.setColours(currentValue)
        }
        FormCard.FormDelegateSeparator {}
        FormCard.FormSwitchDelegate {
            objectName: "showCover"
            text: i18n("Show a cover picture on the dashboard")
            checked: page.art.cover !== "none"
            onToggled: page.settings.setCover(!checked ? "none" : page.art.owned.includes("cover") ? "own" : "default")
        }
        FormCard.FormDelegateSeparator {}
        FormCard.FormComboBoxDelegate {
            objectName: "effects"
            readonly property var levels: ["full", "subtle", "off"]
            text: i18n("Picture effects")
            description: !page.app.effects.graphics ? i18n("Off: this computer draws without a graphics card.")
                : Kirigami.Units.longDuration <= 1 ? i18n("Off: animations are turned off in Plasma.")
                : [i18n("Light and motes drift over the cover, and cards tilt, are dealt and turn over."),
                   i18n("Pictures answer the pointer and the focus. Nothing moves by itself."),
                   i18n("Pictures stay still.")][currentIndex]
            displayMode: FormCard.FormComboBoxDelegate.ComboBox
            textRole: "text"
            valueRole: "value"
            model: [
                { value: "full", text: i18n("Full") },
                { value: "subtle", text: i18n("Subtle") },
                { value: "off", text: i18nc("picture effects", "Off") }
            ]
            currentIndex: levels.indexOf(page.settings.effects)
            onActivated: page.settings.setEffects(currentValue)
        }
    }

    FormCard.FormHeader { maximumWidth: Kirigami.Units.gridUnit * 40; title: i18n("Pictures") }
    Kit.Notice {
        Layout.fillWidth: true
        Layout.leftMargin: Math.max(Kirigami.Units.gridUnit, (page.width - Kirigami.Units.gridUnit * 40) / 2)
        Layout.rightMargin: Layout.leftMargin
        Layout.bottomMargin: Kirigami.Units.largeSpacing
        type: Kirigami.MessageType.Error
        visible: text !== ""
        text: page.art.problem
    }
    Kit.FormCard {
        Picture {
            slot: "cover"
            name: i18n("Cover")
            ratio: 3
            visible: page.art.cover !== "none"
            note: page.art.cover === "own" ? i18n("Your picture") : page.art.cover === "default" ? i18n("From the deck")
                : page.art.decks.find(deck => page.art.cover === "deck:" + deck.id)?.name ?? ""
            onPicking: applicationWindow().changeCover("")
        }
        FormCard.FormDelegateSeparator { visible: page.art.cover !== "none" }
        Picture { slot: "yours"; name: i18n("Your services") }
        FormCard.FormDelegateSeparator {}
        Picture { slot: "package"; name: i18n("Services from packages") }
        FormCard.FormDelegateSeparator {}
        Picture { slot: "generated"; name: i18n("Generated services") }
        FormCard.FormDelegateSeparator {}
        Picture { slot: "transient"; name: i18n("Transient services") }
        FormCard.FormDelegateSeparator {}
        FormCard.FormButtonDelegate {
            objectName: "resetAll"
            text: i18n("Use the deck's pictures everywhere")
            icon.name: "edit-reset"
            enabled: page.art.busy === "" && (page.art.owned.length > 0 || page.art.cover !== "default")
            onClicked: page.art.resetAll()
        }
    }
    QQC2.Label {
        Layout.fillWidth: true
        Layout.topMargin: Kirigami.Units.largeSpacing
        Layout.leftMargin: Math.max(Kirigami.Units.gridUnit, (page.width - Kirigami.Units.gridUnit * 40) / 2) + Kirigami.Units.gridUnit
        Layout.rightMargin: Layout.leftMargin
        wrapMode: Text.Wrap
        font: Kirigami.Theme.smallFont
        color: Kit.Look.quiet(Kirigami.Theme.textColor, Kirigami.Theme.backgroundColor)
        text: i18n("PNG, JPEG or WebP, up to 32 MB. UnitDeck keeps its own copy, so you can move or delete the original.")
    }

    FormCard.FormHeader { maximumWidth: Kirigami.Units.gridUnit * 40; title: i18n("Watching") }
    Kit.FormCard {
        FormCard.FormSpinBoxDelegate {
            label: i18n("Check for changes every (seconds)")
            from: 1; to: 300
            value: page.settings.refreshSeconds
            status: Kirigami.MessageType.Error
            statusMessage: page.settings.problem
            onValueModified: page.settings.setRefreshSeconds(value)
        }
        FormCard.FormDelegateSeparator {}
        FormCard.FormSpinBoxDelegate {
            label: i18n("Log lines to show")
            from: 50; to: 5000; stepSize: 50
            value: page.settings.journalLines
            onValueModified: page.settings.setJournalLines(value)
        }
    }

    FormCard.FormHeader { maximumWidth: Kirigami.Units.gridUnit * 40; title: i18n("Library") }
    Kit.FormCard {
        FormCard.FormSwitchDelegate {
            text: i18n("Show transient and missing services")
            description: i18n("Services the desktop creates for running apps, and services other units refer to that have no unit file.")
            checked: page.settings.showTransient
            onToggled: page.settings.setShowTransient(checked)
        }
    }

    FormCard.FormHeader { maximumWidth: Kirigami.Units.gridUnit * 40; title: i18n("Unit files") }
    Kit.FormCard {
        FormCard.FormButtonDelegate {
            text: i18n("Reload unit files")
            description: i18n("After editing a unit file: systemctl daemon-reload, system and user level.")
            icon.name: "document-revert"
            onClicked: page.app.services.daemonReload("all")
        }
    }
}
