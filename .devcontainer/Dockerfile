FROM mcr.microsoft.com/devcontainers/base:trixie

ENV DEBIAN_FRONTEND=noninteractive

# Package lists are intentionally kept: debscope reads repository origins from them.
RUN apt-get update && apt-get install -y --no-install-recommends \
        python3 \
        python3-apt \
        python3-gi \
        python3-gi-cairo \
        python3-cairo \
        gir1.2-gtk-4.0 \
        gir1.2-adw-1 \
        adwaita-icon-theme \
        librsvg2-common \
        gtk-update-icon-cache \
        fonts-cantarell \
        libgl1-mesa-dri \
        mesa-vulkan-drivers \
        dbus \
        dbus-daemon \
        polkitd \
        pkexec \
        python3-pytest \
        mypy \
        build-essential \
        devscripts \
        debhelper \
        dh-python \
        pybuild-plugin-pyproject \
        python3-all \
        python3-setuptools \
        lintian \
        desktop-file-utils \
        gettext

RUN echo "vscode ALL=(root) NOPASSWD:ALL" > /etc/sudoers.d/vscode \
    && chmod 0440 /etc/sudoers.d/vscode

COPY polkit/49-debscope-dev.rules /etc/polkit-1/rules.d/49-debscope-dev.rules
RUN chmod 0644 /etc/polkit-1/rules.d/49-debscope-dev.rules
