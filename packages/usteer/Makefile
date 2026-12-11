include $(TOPDIR)/rules.mk

PKG_NAME:=usteer
PKG_VERSION:=2026.09.07
PKG_RELEASE:=4

# Source pinned to the hybrid IPv4 peer transport implementation.
USTEER_SOURCE_COMMIT:=80b47059c6c860672f48dfa0c3fc3d1f8963d10e
PKG_SOURCE:=$(PKG_NAME)-$(PKG_VERSION)-$(USTEER_SOURCE_COMMIT).tar.xz
# stage-sdk.sh places the verified, unpublished source archive here.
PKG_SOURCE_URL:=file://$(TOPDIR)/custom-distfiles
PKG_HASH:=47dfcbc9ac278b6185ebf160ad28bf2faee20a7769f7d07c665053c062c3d4db

PKG_LICENSE:=GPL-2.0-only
PKG_BUILD_DEPENDS:=libpcap
PKG_BUILD_PARALLEL:=1

include $(INCLUDE_DIR)/package.mk
include $(INCLUDE_DIR)/cmake.mk

CMAKE_OPTIONS += -DBUILD_TESTING=ON

define Package/usteer
  SECTION:=net
  CATEGORY:=Network
  TITLE:=Usteer with optional IPv4 unicast updates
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
	$(INSTALL_BIN) $(PKG_BUILD_DIR)/usteerd $(1)/sbin/
	$(INSTALL_BIN) ./files/etc/init.d/usteer $(1)/etc/init.d/usteer
	$(INSTALL_CONF) ./files/etc/config/usteer $(1)/etc/config/usteer
endef

$(eval $(call BuildPackage,usteer))
