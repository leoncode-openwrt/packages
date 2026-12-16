include $(TOPDIR)/rules.mk

PKG_NAME:=usteer
PKG_VERSION:=2026.12.16
PKG_RELEASE:=1

# Source pinned to the hybrid IPv4 peer transport implementation.
USTEER_SOURCE_COMMIT:=dee346ea05f244521849589cdfba1dde91580c0d
PKG_SOURCE:=$(PKG_NAME)-$(PKG_VERSION)-$(USTEER_SOURCE_COMMIT).tar.xz
# stage-sdk.sh places the verified, unpublished source archive here.
PKG_SOURCE_URL:=file://$(TOPDIR)/custom-distfiles
PKG_HASH:=e9b48c6ff0540a04b38eb0b08f60dc26b6e624770b6be369210b8d9cc55801cc

PKG_LICENSE:=GPL-2.0-only
PKG_BUILD_DEPENDS:=libpcap
PKG_BUILD_PARALLEL:=1

include $(INCLUDE_DIR)/package.mk
include $(INCLUDE_DIR)/cmake.mk

CMAKE_OPTIONS += -DBUILD_TESTING=ON

ifndef CONFIG_TARGET_x86_64
USTEER_WLAN_DEPS:=nftables (>=1.0.7), kmod-nft-bridge (>=5.15), iw (>=5.0)
endif

define Package/usteer
  SECTION:=net
  CATEGORY:=Network
  TITLE:=Usteer with optional IPv4 unicast and WLAN broadcast suppression
  EXTRA_DEPENDS:=$(USTEER_WLAN_DEPS)
  DEPENDS:=+libubox +libubus +libblobmsg-json +libnl-tiny
endef

define Package/usteer/description
 Usteer with MTU-bounded updates and optional IPv4 discovery and unicast.
 The existing broadcast transport remains the default.
endef

define Package/usteer/conffiles
/etc/config/usteer
endef

define Package/usteer/install
	$(INSTALL_DIR) $(1)/sbin $(1)/etc/init.d $(1)/etc/config
	$(INSTALL_DIR) $(1)/usr/libexec $(1)/etc/hotplug.d/net
	$(INSTALL_BIN) ./files/usr/libexec/usteer-wlan $(1)/usr/libexec/usteer-wlan
	$(INSTALL_DATA) ./files/etc/hotplug.d/net/99-usteer-wlan $(1)/etc/hotplug.d/net/99-usteer-wlan
	$(INSTALL_BIN) $(PKG_BUILD_DIR)/usteerd $(1)/sbin/
	$(INSTALL_BIN) ./files/etc/init.d/usteer $(1)/etc/init.d/usteer
	$(INSTALL_CONF) ./files/etc/config/usteer $(1)/etc/config/usteer
endef

$(eval $(call BuildPackage,usteer))
