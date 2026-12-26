include $(TOPDIR)/rules.mk

PKG_NAME:=ustp
PKG_VERSION:=2026.12.26~f6572bf9
PKG_RELEASE:=1
PKG_SOURCE_DATE:=2026-12-26
PKG_SOURCE_VERSION:=f6572bf965fa30776a742b4a3752c8ae00405ea9
PKG_SOURCE:=ustp-$(PKG_VERSION).tar.xz
# The exact git archive is supplied with this preparation bundle. No network ref.
PKG_SOURCE_URL:=file://$(TOPDIR)/custom-distfiles
PKG_HASH:=55957b0f74e3c1a5aa2704ad9e3eeb0f35753fc73dd7f987108553cc1df2cf45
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
