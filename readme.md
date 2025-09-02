# SCT_CS_2

Develop a simple image encryption tool using pixel manipulation. Support operations like swapping pixel values or applying a basic mathematical
operation to each pixel.

## Table of Contents

- [Description](#description)
- [Installation](#installation)
- [Usage](#usage)
- [Contributing](#contributing)
- [License](#license)

## Description

- A Simple image encryption tool using pixel manipulation. Support operations like swapping pixel values or applying a basic mathematical operation to each pixel.
- Two reversible operations: deterministic pixel-permutation (swap/shuffle) and pixel-value transformation (XOR or ADD modulo 256).
- Works on RGB/RGBA images (preserves alpha channel).
- Deterministic key handling via SHA-256 derived seeds (so same passphrase reproduces same result).
- CLI interface.

## Technologies Used

- Vanilla javascript.
- C language

## Installation

To run the IMDb Clone web application locally, follow these steps:

- Clone the repository to your local machine.
- `git clone https://github.com/Furqan01510/SCT_CS_2.git`
### Windows
- `pip install pillow numpy`
- `python pixelcrypt.py`
### Linux or macOS
- `chmod +x pixelcrypt.py`
- `./pixelcrypt.py`

- `python pixelcrypt.py encrypt --in myphoto.png --out secret.png --key "mypassword" --method perm_xor`

## Usage

- Understand deterministic randomness
- Practice reversible encryption
- See how swapping pixels or modifying values changes the image visually.

## Contributing

- Contributions to the project are welcome! If you have any ideas, bug fixes, or improvements, feel free to submit a pull request or open an issue on the project's repository.

## License

The SCT_CS_2 project is licensed under the [MIT License](https://opensource.org/licenses/MIT). Please refer to the LICENSE file for more information.
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## Contact

- For any questions or inquiries, please feel free to reach out to the project maintainer at <furqan01510@gamil.com>
- You can also find more information on my linkedin website https://www.linkedin.com/in/furqan01510/
