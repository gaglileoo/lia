#pragma once
// Verbindung zum Raspberry Pi ueber USB (CDC). Textbefehle, je eine Zeile, plus Audio-Bloecke.
namespace SerialLink {
  void begin();
  void update();  // aus loop(); einziger Schreiber auf Serial nach dem Start
}
