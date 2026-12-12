include $(TOPDIR)/rules.mk

PKG_NAME:=cake-autorate
PKG_VERSION:=2026.12.12.1~5da5f328
PKG_RELEASE:=1
PKG_SOURCE_DATE:=2026-12-12
PKG_SOURCE_VERSION:=5da5f328d10966d010b7b8493eca9718a826004c
PKG_SOURCE:=$(PKG_NAME)-$(PKG_VERSION).tar.xz
PKG_SOURCE_URL:=file://$(TOPDIR)/custom-distfiles
PKG_HASH:=db10b6812972a3ff6fedca2fe1c1fb6fc73269fff9599ce5bef69bba4bc44a7e
PKG_LICENSE:=GPL-2.0
PKG_LICENSE_FILES:=LICENCE.md

include $(INCLUDE_DIR)/package.mk

define Package/cake-autorate
  SECTION:=net
  CATEGORY:=Network
  TITLE:=Adaptive bandwidth control for CAKE (LeonCode)
  URL:=https://github.com/leoncode-openwrt/cake-autorate
  EXTRA_DEPENDS:=bash (>=5.1), fping (>=5.0), sqm-scripts (>=1.6)
endef

define Package/cake-autorate/description
 Adjust existing CAKE shapers using load and latency measurements.
 Requires a user-provided profile before the managed service can start.
endef

define Build/Configure
endef

define Build/Compile
endef

define Package/cake-autorate/install
	$(INSTALL_DIR) $(1)/usr/lib/cake-autorate $(1)/etc/init.d $(1)/usr/share/cake-autorate
	$(INSTALL_BIN) $(PKG_BUILD_DIR)/cake-autorate.sh $(1)/usr/lib/cake-autorate/
	$(INSTALL_DATA) $(PKG_BUILD_DIR)/defaults.sh $(PKG_BUILD_DIR)/lib.sh $(1)/usr/lib/cake-autorate/
	$(INSTALL_DATA) $(PKG_BUILD_DIR)/config.primary.sh $(1)/usr/share/cake-autorate/config.primary.sh.example
	$(INSTALL_DATA) $(PKG_BUILD_DIR)/LICENCE.md $(1)/usr/share/cake-autorate/
	$(INSTALL_BIN) ./files/cake-autorate-managed.init $(1)/etc/init.d/cake-autorate-managed
endef

$(eval $(call BuildPackage,cake-autorate))
