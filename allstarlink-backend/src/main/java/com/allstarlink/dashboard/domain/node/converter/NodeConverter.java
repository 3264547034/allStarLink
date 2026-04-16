package com.allstarlink.dashboard.domain.node.converter;

import com.allstarlink.dashboard.domain.node.dao.entity.AllStarLinkNodeDO;
import com.allstarlink.dashboard.domain.node.dao.entity.ArednNodeDO;
import com.allstarlink.dashboard.domain.node.dao.entity.BrandMeisterNodeDO;
import com.allstarlink.dashboard.domain.node.model.response.AllStarLinkNodeDetailResponse;
import com.allstarlink.dashboard.domain.node.model.response.AllStarLinkNodeSummaryResponse;
import com.allstarlink.dashboard.domain.node.model.response.ArednNodeDetailResponse;
import com.allstarlink.dashboard.domain.node.model.response.ArednNodeSummaryResponse;
import com.allstarlink.dashboard.domain.node.model.response.BrandMeisterNodeDetailResponse;
import com.allstarlink.dashboard.domain.node.model.response.BrandMeisterNodeSummaryResponse;
import org.springframework.stereotype.Component;

/**
 * 节点查询对象转换器。
 *
 * @author Codex
 */
@Component
public class NodeConverter {

    /**
     * 转换 AllStarLink 节点列表对象。
     *
     * @param dataObject 数据对象
     * @return 列表返回对象
     */
    public AllStarLinkNodeSummaryResponse toAllStarLinkSummaryResponse(AllStarLinkNodeDO dataObject) {
        AllStarLinkNodeSummaryResponse response = new AllStarLinkNodeSummaryResponse();
        response.setNodeId(dataObject.getNodeId());
        response.setNodeType(dataObject.getNodeType());
        response.setCallsign(dataObject.getCallsign());
        response.setFrequency(dataObject.getFrequency());
        response.setTone(dataObject.getTone());
        response.setSiteName(dataObject.getSiteName());
        response.setCountry(dataObject.getCountry());
        response.setCity(dataObject.getCity());
        response.setActive(dataObject.getIsActive());
        response.setLastSeen(dataObject.getLastSeen());
        response.setCurrentLinkCount(dataObject.getCurrentLinkCount());
        response.setUpdateTime(dataObject.getUpdateTime());
        return response;
    }

    /**
     * 转换 AllStarLink 节点详情对象。
     *
     * @param dataObject 数据对象
     * @return 详情返回对象
     */
    public AllStarLinkNodeDetailResponse toAllStarLinkDetailResponse(AllStarLinkNodeDO dataObject) {
        AllStarLinkNodeDetailResponse response = new AllStarLinkNodeDetailResponse();
        response.setNodeId(dataObject.getNodeId());
        response.setNodeType(dataObject.getNodeType());
        response.setCallsign(dataObject.getCallsign());
        response.setFrequency(dataObject.getFrequency());
        response.setTone(dataObject.getTone());
        response.setOwner(dataObject.getOwner());
        response.setAffiliation(dataObject.getAffiliation());
        response.setSiteName(dataObject.getSiteName());
        response.setFeatures(dataObject.getFeatures());
        response.setAffiliationType(dataObject.getAffiliationType());
        response.setCountry(dataObject.getCountry());
        response.setContinent(dataObject.getContinent());
        response.setCity(dataObject.getCity());
        response.setActive(dataObject.getIsActive());
        response.setLastSeen(dataObject.getLastSeen());
        response.setNodeRank(dataObject.getNodeRank());
        response.setMobilityType(dataObject.getMobilityType());
        response.setFirstSeenAt(dataObject.getFirstSeenAt());
        response.setCreateTime(dataObject.getCreateTime());
        response.setUpdateTime(dataObject.getUpdateTime());
        response.setLatitude(dataObject.getLatitude());
        response.setLongitude(dataObject.getLongitude());
        response.setLocationDesc(dataObject.getLocationDesc());
        response.setMobile(dataObject.getIsMobile());
        response.setAppVersion(dataObject.getAppVersion());
        response.setBridge(dataObject.getIsBridge());
        response.setAccessWebtransceiver(dataObject.getAccessWebtransceiver());
        response.setIpAddress(dataObject.getIpAddress());
        response.setTimezoneOffset(dataObject.getTimezoneOffset());
        response.setNnx(dataObject.getIsNnx());
        response.setHardwareType(dataObject.getHardwareType());
        response.setTotalKeyups(dataObject.getTotalKeyups());
        response.setHistoryTotalKeyups(dataObject.getHistoryTotalKeyups());
        response.setTotalTxTime(dataObject.getTotalTxTime());
        response.setHistoryTxTime(dataObject.getHistoryTxTime());
        response.setAvgTalkLength(dataObject.getAvgTalkLength());
        response.setAccessTelephoneportal(dataObject.getAccessTelephoneportal());
        response.setAccessFunctionlist(dataObject.getAccessFunctionlist());
        response.setAccessReverseautopatch(dataObject.getAccessReverseautopatch());
        response.setSeqno(dataObject.getSeqno());
        response.setTimeout(dataObject.getTimeout());
        response.setApprptuptime(dataObject.getApprptuptime());
        response.setTotalexecdcommands(dataObject.getTotalexecdcommands());
        response.setMaxUptime(dataObject.getMaxUptime());
        response.setCurrentLinkCount(dataObject.getCurrentLinkCount());
        return response;
    }

    /**
     * 转换 AREDN 节点列表对象。
     *
     * @param dataObject 数据对象
     * @return 列表返回对象
     */
    public ArednNodeSummaryResponse toArednSummaryResponse(ArednNodeDO dataObject) {
        ArednNodeSummaryResponse response = new ArednNodeSummaryResponse();
        response.setName(dataObject.getName());
        response.setCallsign(dataObject.getCallsign());
        response.setOnline(dataObject.getOnline());
        response.setCountry(dataObject.getCountry());
        response.setCity(dataObject.getCity());
        response.setLatitude(dataObject.getLatitude());
        response.setLongitude(dataObject.getLongitude());
        response.setLastSeen(dataObject.getLastSeen());
        response.setDeviceModel(dataObject.getDeviceModel());
        response.setFirmwareVersion(dataObject.getFirmwareVersion());
        response.setRfStatus(dataObject.getRfStatus());
        response.setActiveTunnelCount(dataObject.getActiveTunnelCount());
        response.setUpdateTime(dataObject.getUpdateTime());
        return response;
    }

    /**
     * 转换 AREDN 节点详情对象。
     *
     * @param dataObject 数据对象
     * @return 详情返回对象
     */
    public ArednNodeDetailResponse toArednDetailResponse(ArednNodeDO dataObject) {
        ArednNodeDetailResponse response = new ArednNodeDetailResponse();
        response.setId(dataObject.getId());
        response.setName(dataObject.getName());
        response.setCallsign(dataObject.getCallsign());
        response.setOnline(dataObject.getOnline());
        response.setLat(dataObject.getLat());
        response.setLon(dataObject.getLon());
        response.setMlat(dataObject.getMlat());
        response.setMlon(dataObject.getMlon());
        response.setLatitude(dataObject.getLatitude());
        response.setLongitude(dataObject.getLongitude());
        response.setGridsquare(dataObject.getGridsquare());
        response.setCountry(dataObject.getCountry());
        response.setContinent(dataObject.getContinent());
        response.setCity(dataObject.getCity());
        response.setLastSeen(dataObject.getLastSeen());
        response.setFirstSeen(dataObject.getFirstSeen());
        response.setDeviceModel(dataObject.getDeviceModel());
        response.setBoardId(dataObject.getBoardId());
        response.setHardware(dataObject.getHardware());
        response.setFirmwareMfg(dataObject.getFirmwareMfg());
        response.setFirmwareVersion(dataObject.getFirmwareVersion());
        response.setMeshGateway(dataObject.getMeshGateway());
        response.setMeshSupernode(dataObject.getMeshSupernode());
        response.setDescription(dataObject.getDescription());
        response.setActiveTunnelCount(dataObject.getActiveTunnelCount());
        response.setLegacyTunnelCount(dataObject.getLegacyTunnelCount());
        response.setWireguardTunnelCount(dataObject.getWireguardTunnelCount());
        response.setRfStatus(dataObject.getRfStatus());
        response.setRfMode(dataObject.getRfMode());
        response.setUptime(dataObject.getUptime());
        response.setDtdlinkIp(dataObject.getDtdlinkIp());
        response.setFreememory(dataObject.getFreememory());
        response.setNodeDetails(dataObject.getNodeDetails());
        response.setTunnels(dataObject.getTunnels());
        response.setMeshrf(dataObject.getMeshrf());
        response.setSysinfo(dataObject.getSysinfo());
        response.setInterfaces(dataObject.getInterfaces());
        response.setBatchNo(dataObject.getBatchNo());
        response.setCreateTime(dataObject.getCreateTime());
        response.setUpdateTime(dataObject.getUpdateTime());
        return response;
    }

    /**
     * 转换 BrandMeister 节点列表对象。
     *
     * @param dataObject 数据对象
     * @return 列表返回对象
     */
    public BrandMeisterNodeSummaryResponse toBrandMeisterSummaryResponse(BrandMeisterNodeDO dataObject) {
        BrandMeisterNodeSummaryResponse response = new BrandMeisterNodeSummaryResponse();
        response.setNodeId(dataObject.getNodeId());
        response.setCallsign(dataObject.getCallsign());
        response.setDeviceType(dataObject.getDeviceType());
        response.setCountry(dataObject.getCountry());
        response.setContinent(dataObject.getContinent());
        response.setCity(dataObject.getCity());
        response.setOnline(dataObject.getOnline());
        response.setMasterId(dataObject.getMasterId());
        response.setUpdateTime(dataObject.getUpdateTime());
        return response;
    }

    /**
     * 转换 BrandMeister 节点详情对象。
     *
     * @param dataObject 数据对象
     * @return 详情返回对象
     */
    public BrandMeisterNodeDetailResponse toBrandMeisterDetailResponse(BrandMeisterNodeDO dataObject) {
        BrandMeisterNodeDetailResponse response = new BrandMeisterNodeDetailResponse();
        response.setId(dataObject.getId());
        response.setBatchNo(dataObject.getBatchNo());
        response.setNodeId(dataObject.getNodeId());
        response.setCallsign(dataObject.getCallsign());
        response.setDeviceType(dataObject.getDeviceType());
        response.setHardware(dataObject.getHardware());
        response.setFirmware(dataObject.getFirmware());
        response.setTerminalType(dataObject.getTerminalType());
        response.setCountry(dataObject.getCountry());
        response.setContinent(dataObject.getContinent());
        response.setCity(dataObject.getCity());
        response.setOnline(dataObject.getOnline());
        response.setAgent(dataObject.getAgent());
        response.setTx(dataObject.getTx());
        response.setRx(dataObject.getRx());
        response.setColorcode(dataObject.getColorcode());
        response.setStatusCode(dataObject.getStatusCode());
        response.setStatusText(dataObject.getStatusText());
        response.setMasterId(dataObject.getMasterId());
        response.setLat(dataObject.getLat());
        response.setLon(dataObject.getLon());
        response.setWebsite(dataObject.getWebsite());
        response.setPep(dataObject.getPep());
        response.setAgl(dataObject.getAgl());
        response.setPriorityDescription(dataObject.getPriorityDescription());
        response.setDescription(dataObject.getDescription());
        response.setExtra(dataObject.getExtra());
        response.setCreateTime(dataObject.getCreateTime());
        response.setUpdateTime(dataObject.getUpdateTime());
        return response;
    }
}
