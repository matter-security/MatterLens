            @Override // chip.devicecontroller.OpenCommissioningCallback
            public void onSuccess(long j, String str, String str2) {
                era.a("sendEnhancedCommissioningCommand : qrCode=", str2, " manualPairingCode=", str, ThingMatterMultipleFabricDevice.TAG);
                if (ThingMatterMultipleFabricDevice.this.mEnhancedCommissioningDataCallback != null) {
                    IThingMatterMultipleFabricDevice.SetupCodePayload setupCodePayload = new IThingMatterMultipleFabricDevice.SetupCodePayload(str2, str);
                    pbpdbqp pbpdbqpVar = pbpdbqp.this;
                    setupCodePayload.duration = pbpdbqpVar.bppdpdq.duration;
                    ThingMatterMultipleFabricDevice.this.mEnhancedCommissioningDataCallback.pdqppqb(setupCodePayload);
                    ThingMatterMultipleFabricDevice.this.mEnhancedCommissioningDataCallback = null;
                }
            }
        }

        public pbpdbqp(long j, ThingMatterDeviceBean thingMatterDeviceBean, IThingMatterMultipleFabricDevice.MultipleFabricPasscode multipleFabricPasscode) {
            this.bdpdqbp = j;
            this.pdqppqb = thingMatterDeviceBean;
            this.bppdpdq = multipleFabricPasscode;
        }

        @Override // com.thingclips.sdk.matter.api.ConnectedDeviceCallback
        public void onConnectionFailure(long j, String str) {
            gr8.a("sendEnhancedCommissioningCommand onConnectionFailure: ", str, ThingMatterMultipleFabricDevice.TAG);
            IThingDataCallback iThingDataCallback = ThingMatterMultipleFabricDevice.this.mEnhancedCommissioningDataCallback;
            if (iThingDataCallback != null) {
                iThingDataCallback.bdpdqbp(MatterErrorCode.CONNECT_DEVICE_FAILED, str);
                ThingMatterMultipleFabricDevice.this.mEnhancedCommissioningDataCallback = null;
            }
        }

        @Override // com.thingclips.sdk.matter.api.ConnectedDeviceCallback
        public void onDeviceConnected(long j) {
            ChipDeviceController deviceController = com.thingclips.sdk.matterlib.bpbbqdb.qpppdqb().getDeviceController(this.bdpdqbp);
            if (deviceController != null) {
                ddbbppb.bdpdqbp(this.pdqppqb, deviceController);
                IThingMatterMultipleFabricDevice.MultipleFabricPasscode multipleFabricPasscode = this.bppdpdq;
                deviceController.openPairingWindowWithPINCallback(j, multipleFabricPasscode.duration, multipleFabricPasscode.iteration, multipleFabricPasscode.discriminator, Long.valueOf(multipleFabricPasscode.passcode), new bdpdqbp());
            } else {
                IThingDataCallback iThingDataCallback = ThingMatterMultipleFabricDevice.this.mEnhancedCommissioningDataCallback;
                if (iThingDataCallback != null) {
                    iThingDataCallback.bdpdqbp(MatterErrorCode.ERROR_CODE_DEVICE_CONTROLLER_UNINITIALIZED, "Matter device controller uninitialized.");
                    ThingMatterMultipleFabricDevice.this.mEnhancedCommissioningDataCallback = null;
                }
            }
        }
    }

    public class pbpdpdp implements IThingDataCallback<String> {
        public final /* synthetic */ Integer bdpdqbp;

        public class bdpdqbp implements IThingDataCallback<String> {
            public bdpdqbp() {
            }

            @Override // com.thingclips.smart.sdk.api.IThingDataCallback
            /* JADX INFO: renamed from: bdpdqbp, reason: merged with bridge method [inline-methods] */
            public void pdqppqb(String str) {
                L.i(ThingMatterMultipleFabricDevice.TAG, "remove_fabric");
                IThingDataCallback iThingDataCallback = ThingMatterMultipleFabricDevice.this.mRemoveFabricDataCallback;
                if (iThingDataCallback != null) {
                    iThingDataCallback.pdqppqb(0);
                    ThingMatterMultipleFabricDevice.this.mRemoveFabricDataCallback = null;
        L.i(TAG, "getMultipleFabricPasscode start: forceRefresh： false");
        new qqqpdpb().bdpdqbp(this.devId, z, new pppbppp());
    }

    /* JADX INFO: Access modifiers changed from: private */
    public void openCommissioningWindow(IThingMatterMultipleFabricDevice.MultipleFabricPasscode multipleFabricPasscode, int i, int i2) {
        publishCommandInPipeline(MATTER_COMMAND, MatterCommandUtils.INSTANCE.getOpenParingWindowCommand(this.devId, multipleFabricPasscode, i, i2), new pbbppqb(multipleFabricPasscode));
    }

    private void processResult() {
        ThingMatterAttributeBasicInfo thingMatterAttributeBasicInfoWarpBaseAttributes = MatterCommandUtils.INSTANCE.warpBaseAttributes(this.attributesJsonArray);
            this.mReadSupportedFabricsDataCallback = null;
        }
    }

    @Override // com.thingclips.smart.sdk.api.IThingMatterMultipleFabricDevice
    public void removeFabric(Integer num, IThingDataCallback<Integer> iThingDataCallback) {
        this.mRemoveFabricDataCallback = iThingDataCallback;
        publishCommandInPipeline(MATTER_COMMAND, MatterCommandUtils.INSTANCE.readCurrentFabricIndex(), new pbpdpdp(num));
    }

    @Override // com.thingclips.smart.sdk.api.IThingMatterMultipleFabricDevice
