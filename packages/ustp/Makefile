include $(TOPDIR)/rules.mk

PKG_NAME:=ustp
PKG_VERSION:=2026.12.16~15208e0f
PKG_RELEASE:=1
PKG_SOURCE_DATE:=2026-12-16
PKG_SOURCE_VERSION:=15208e0f8340568f424b31250c133b6645c5849c
PKG_SOURCE:=ustp-$(PKG_VERSION).tar.xz
# The exact git archive is supplied with this preparation bundle. No network ref.
PKG_SOURCE_URL:=file://$(TOPDIR)/custom-distfiles
PKG_HASH:=87f4db97db66c933843d65659b39c97125b93b488893db599fb93bf4d754987b
PKG_LICENSE:=GPL-2.0
PKG_BUILD_FLAGS:=lto

include $(INCLUDE_DIR)/package.mk
include $(INCLUDE_DIR)/cmake.mk

CMAKE_OPTIONS += -DBUILD_TESTING=OFF

define Package/ustp
  SECTION:=net
  CATEGORY:=Network
  TITLE:=OpenWrt STP/RSTP daemon (LeonCode)
  DEPENDS:=+libubox +libubus
endef

TARGET_CFLAGS += -I$(STAGING_DIR)/usr/include

define Package/ustp/install
	$(INSTALL_DIR) $(1)/sbin $(1)/etc/init.d
	$(INSTALL_BIN) $(PKG_BUILD_DIR)/ipkg-install/sbin/* $(1)/sbin/
	$(INSTALL_BIN) ./files/ustpd.init $(1)/etc/init.d/ustpd
endef

$(eval $(call BuildPackage,ustp))
