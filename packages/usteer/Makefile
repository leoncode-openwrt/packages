include $(TOPDIR)/rules.mk

PKG_NAME:=usteer
PKG_VERSION:=2026.12.26
PKG_RELEASE:=1

# Source pinned to the hybrid IPv4 transport with optional zstd level 1.
USTEER_SOURCE_COMMIT:=7e8e9f88a1d7097e19811bb0cc70d3ac7063c27a
PKG_SOURCE:=$(PKG_NAME)-$(PKG_VERSION)-$(USTEER_SOURCE_COMMIT).tar.xz
# build-prepared.sh copies the pinned source archive here.
PKG_SOURCE_URL:=file://$(TOPDIR)/custom-distfiles
PKG_HASH:=a6aff7163f38e2744eb4cdaf55395f3254a82324263d1a23f434949dc0eda048

PKG_LICENSE:=GPL-2.0-only
PKG_BUILD_DEPENDS:=libpcap
PKG_BUILD_PARALLEL:=1

include $(INCLUDE_DIR)/package.mk
include $(INCLUDE_DIR)/cmake.mk

CMAKE_OPTIONS += -DBUILD_TESTING=ON

ifndef CONFIG_TARGET_x86_64
USTEER_AP_DEPS:=nftables (>=1.0.7), kmod-nft-bridge (>=5.15), iw (>=5.0), libzstd (>=1.5.7)
endif

define Package/usteer
  SECTION:=net
  CATEGORY:=Network
  TITLE:=Usteer with optional IPv4 unicast and WLAN broadcast suppression
  EXTRA_DEPENDS:=$(USTEER_AP_DEPS)
  DEPENDS:=+libubox +libubus +libblobmsg-json +libnl-tiny
endef

define Package/usteer/description
 Usteer with MTU-bounded updates and optional IPv4 discovery and unicast.
 AP packages include the runtime dependency for zstd level 1.
 Broadcast and uncompressed updates remain the defaults.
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
