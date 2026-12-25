.class Lcom/reactnativecommunity/webview/OpenFlixBridge$3;
.super Ljava/lang/Object;
.source "OpenFlixBridge.java"

# interfaces
.implements Ljava/lang/Runnable;


# annotations
.annotation system Ldalvik/annotation/EnclosingMethod;
    value = Lcom/reactnativecommunity/webview/OpenFlixBridge;->downloadUpdate(Ljava/lang/String;)V
.end annotation

.annotation system Ldalvik/annotation/InnerClass;
    accessFlags = 0x0
    name = null
.end annotation


# instance fields
.field final synthetic this$0:Lcom/reactnativecommunity/webview/OpenFlixBridge;

.field final synthetic val$downloadUrl:Ljava/lang/String;


# direct methods
.method constructor <init>(Lcom/reactnativecommunity/webview/OpenFlixBridge;Ljava/lang/String;)V
    .locals 0
    .annotation system Ldalvik/annotation/MethodParameters;
        accessFlags = {
            0x8010,
            0x1010
        }
        names = {
            null,
            null
        }
    .end annotation

    .annotation system Ldalvik/annotation/Signature;
        value = {
            "()V"
        }
    .end annotation

    .line 151
    iput-object p1, p0, Lcom/reactnativecommunity/webview/OpenFlixBridge$3;->this$0:Lcom/reactnativecommunity/webview/OpenFlixBridge;

    iput-object p2, p0, Lcom/reactnativecommunity/webview/OpenFlixBridge$3;->val$downloadUrl:Ljava/lang/String;

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method


# virtual methods
.method public run()V
    .locals 2

    .line 155
    :try_start_0
    iget-object v0, p0, Lcom/reactnativecommunity/webview/OpenFlixBridge$3;->this$0:Lcom/reactnativecommunity/webview/OpenFlixBridge;

    invoke-static {v0}, Lcom/reactnativecommunity/webview/OpenFlixBridge;->-$$Nest$fgetmActivity(Lcom/reactnativecommunity/webview/OpenFlixBridge;)Landroid/app/Activity;

    move-result-object v0

    iget-object v1, p0, Lcom/reactnativecommunity/webview/OpenFlixBridge$3;->val$downloadUrl:Ljava/lang/String;

    invoke-static {v0, v1}, Lcom/reactnativecommunity/webview/NMUpdateManager;->handleUpdateClick(Landroid/app/Activity;Ljava/lang/String;)V
    :try_end_0
    .catchall {:try_start_0 .. :try_end_0} :catchall_0

    .line 160
    goto :goto_0

    .line 158
    :catchall_0
    move-exception v0

    .line 159
    iget-object v0, p0, Lcom/reactnativecommunity/webview/OpenFlixBridge$3;->this$0:Lcom/reactnativecommunity/webview/OpenFlixBridge;

    const-string v1, "Failed to open download link"

    invoke-virtual {v0, v1}, Lcom/reactnativecommunity/webview/OpenFlixBridge;->showToast(Ljava/lang/String;)V

    .line 161
    :goto_0
    return-void
.end method
